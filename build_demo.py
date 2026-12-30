"""Build GitHub Pages from the shared UI, fictional fixtures and Python priority rules."""
from datetime import datetime
import json
from pathlib import Path
from shutil import copyfile

from backend.tickets import CATEGORIES, IMPACTS, STATUSES, new_ticket
from server import SITE, samples

OUT = SITE.parent / ".work" / "pages"


def demo_data():
    # Generate from the built-in examples only. Never read the user's database.
    class Fixtures(list):
        def save(self, ticket):
            self.append(ticket)

    rows = Fixtures()
    samples(rows)
    reference = datetime.fromisoformat(rows[0]["created"]).timestamp() + 6 * 60
    for ticket in rows:
        ticket.pop("created")
        ticket.pop("updated")
        for entry in ticket["history"]:
            at = datetime.fromisoformat(entry.pop("time")).timestamp()
            entry["secondsAgo"] = round(reference - at)
    priorities = {}
    for category in CATEGORIES:
        priorities[category] = {}
        for impact in IMPACTS:
            example = new_ticket({**rows[0], "category": category, "impact": impact})
            priorities[category][impact] = example["priority"]
    return {"samples": rows, "priorities": priorities, "statuses": STATUSES}


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    for asset in ("mark.svg", "style.css", "app.js"):
        copyfile(SITE / asset, OUT / asset)
    html = (SITE / "index.html").read_text(encoding="utf-8")
    html = html.replace("<!-- browser-demo -->", '<script src="./demo.js" defer></script>')
    html = html.replace("Local demo", "Browser demo")
    html = html.replace("Use sample details only. Leave out passwords and sensitive data.",
                        "Use fictional details. Tickets stay in this tab and no email is sent.")
    html = html.replace("<head>", """<head>
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'">
<meta name="description" content="Try Relay, a browser demo of IT incident reporting, priority assignment and ticket resolution.">""")
    html = html.replace("</main>", """<footer class="demo-footer">
  <span>Sample data. Changes stay in this tab.</span>
  <a href="https://github.com/deeraj15/aws-incident-management-system" target="_blank" rel="noopener noreferrer">View project on GitHub ↗</a>
</footer>
</main>""")
    (OUT / "index.html").write_text(html, encoding="utf-8")
    script = (SITE / "demo.js").read_text(encoding="utf-8")
    (OUT / "demo.js").write_text(script.replace("/* FIXTURES */", json.dumps(demo_data())), encoding="utf-8")
    (OUT / ".nojekyll").touch()
    print(f"Built static demo in {OUT}")


if __name__ == "__main__":
    build()
