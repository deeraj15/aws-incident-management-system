"""Ticket rules shared by the local service desk and the AWS Lambda handler."""
from datetime import datetime, timezone
import logging
from uuid import uuid4

CATEGORIES = ("Hardware", "Software", "Network", "Access", "Security", "Other")
IMPACTS = ("One person", "Several people", "Entire company")
STATUSES = ("Open", "In progress", "Resolved")
log = logging.getLogger("relay")
log.setLevel(logging.INFO)


class BadRequest(ValueError):
    pass


class Conflict(Exception):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def field(data, key, limit, choices=None):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > limit:
        raise BadRequest(f"Enter a {key} between 1 and {limit} characters.")
    value = value.strip()
    if choices and value not in choices:
        raise BadRequest(f"Choose a valid {key}.")
    return value


def new_ticket(data, *, number=None, at=None):
    category = field(data, "category", 20, CATEGORIES)
    impact = field(data, "impact", 24, IMPACTS)
    if category == "Security" or impact == "Entire company":
        priority = "High"
    elif impact == "Several people":
        priority = "Medium"
    else:
        priority = "Low"
    created = at or now()
    return {
        "id": number or "INC-" + uuid4().hex[:8].upper(),
        "requester": field(data, "requester", 60),
        "subject": field(data, "subject", 100),
        "description": field(data, "description", 1000),
        "category": category, "impact": impact, "priority": priority,
        "status": "Open", "created": created, "updated": created,
        "history": [{"status": "Open", "time": created}],
    }


def change(ticket, status, at=None):
    if ticket["status"] == status:
        return ticket
    when = at or now()
    return {**ticket, "status": status, "updated": when,
            "history": ticket["history"] + [{"status": status, "time": when}]}


def alert(ticket):
    # Keep personal details and user-entered text out of logs and notifications.
    return f"{ticket['id']} · {ticket['priority']} priority · {ticket['category']} · {ticket['impact']}"


def handle(event, store, notify=None):
    """Small action API. A failed notification must never undo a saved ticket."""
    if not isinstance(event, dict):
        raise BadRequest("Expected a JSON object.")
    action = event.get("action")
    if action == "list":
        return {"tickets": sorted(store.all(), key=lambda t: t["created"], reverse=True)}
    if action == "create":
        ticket = new_ticket(event)
        store.save(ticket)
        log.info("ticket_created id=%s priority=%s", ticket["id"], ticket["priority"])
        delivery = "preview"
        if notify:
            try:
                notify(alert(ticket))
                delivery = "published"
            except Exception as exc:
                delivery = "failed"
                log.error("notification_failed id=%s error=%s", ticket["id"], type(exc).__name__)
        return {"ticket": ticket, "notification": delivery, "preview": alert(ticket)}
    if action == "update":
        ticket_id = field(event, "id", 32)
        status = field(event, "status", 20, STATUSES)
        old = store.get(ticket_id)
        if not old:
            raise BadRequest("Ticket not found.")
        ticket = change(old, status)
        if ticket is not old:
            store.save(ticket, old)
            log.info("status_changed id=%s status=%s", ticket_id, status)
        return {"ticket": ticket}
    raise BadRequest("Unknown action.")


def respond(event, store, notify=None):
    try:
        return handle(event, store, notify)
    except BadRequest as exc:
        log.warning("request_rejected")
        return {"error": str(exc), "code": 400}
    except Conflict:
        log.warning("write_conflict")
        return {"error": "Ticket changed. Refresh the queue and try again.", "code": 409}
    except Exception as exc:
        log.error("request_failed error=%s", type(exc).__name__)
        return {"error": "The ticket service is unavailable. Try again.", "code": 500}
