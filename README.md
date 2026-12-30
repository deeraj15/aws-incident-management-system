# Relay — IT incident management and monitoring

[**Download the browser demo**](https://github.com/deeraj15/aws-incident-management-system/archive/refs/heads/gh-pages.zip) · [Try a sample incident](#try-a-sample-incident) · [Run with Python](#run-with-python) · [Explore the AWS design](#aws-design)

Relay is a service desk for reporting IT problems and tracking them through resolution. A support engineer can prioritize a company-wide outage over a single laptop problem, review the status history and check what an alert would tell the support team.

**Try it without signing in.** [Download the demo ZIP](https://github.com/deeraj15/aws-incident-management-system/archive/refs/heads/gh-pages.zip), extract it and open `index.html` in Chrome. No installation is required. The demo starts with ten fictional tickets and keeps changes in the current tab. Use sample data only. The demo sends no email and makes no requests to AWS.

**Online access.** [Open the GitHub Pages version](https://deeraj15.github.io/aws-incident-management-system/) once the [Pages deployment](https://github.com/deeraj15/aws-incident-management-system/actions?query=branch%3Agh-pages) succeeds. The ZIP works independently of the deployment.

![Relay desktop queue showing priority, status, requester and time for IT incidents](docs/demo.png)

## Try a sample incident

1. Select **New ticket**. Enter **Sam Roy** as the requester and **Wi-Fi unavailable in meeting rooms** as the subject.
2. Choose **Network** and **Several people**. Enter “Five people cannot connect in either meeting room. The wired network still works.”
3. Select **Create ticket**. The report appears at the top of the queue with **Medium** priority and **Open** status.
4. Open the row, change **Ticket status** to **In progress** and save. Once the affected employees confirm service is restored, repeat with **Resolved**.
5. Open **Activity**. Read the entries for your ticket from bottom to top to follow the work. You can also search for its ID in **Tickets**.

| Report an issue | Review the alert and save a status |
| --- | --- |
| ![New ticket form for the meeting room Wi-Fi issue](docs/form.png) | ![Ticket detail with status history, a support alert preview and the Resolved option selected](docs/resolution.png) |

![Activity log for the same ticket showing Open, In progress and Resolved](docs/history.png)

<details>
<summary>See the phone layout</summary>

<img src="docs/mobile.png" width="325" alt="Mobile incident list with priority filters and four status counts">

</details>

## How Relay assigns priority

The first matching rule wins. In the Python backend, the server calculates the priority even if a client supplies its own value.

| Priority | Rule | Example |
| --- | --- | --- |
| **High** | A security issue or the entire company is affected | One person reports a phishing email |
| **Medium** | Several people are affected | Five people lose meeting room Wi-Fi |
| **Low** | One person has another type of issue | One laptop screen flickers |

Priority describes urgency. Status records progress. A high-priority incident can be resolved, reopened and reviewed without losing earlier timestamps.

## Ways to run Relay

| Mode | What runs | Where tickets go |
| --- | --- | --- |
| [Live demo](https://deeraj15.github.io/aws-incident-management-system/) | HTML, CSS and JavaScript on GitHub Pages | Browser session storage, scoped to the tab |
| Local service desk | Python's standard library and the same interface | SQLite on your computer |
| AWS simulation | Python Lambda handler, Boto3 and Moto | In-memory DynamoDB and SNS simulations |

The [demo builder](build_demo.py) generates the browser's priority table from the Python rules and includes only fictional examples. When a browser blocks session storage, changes last until the page reloads.

## AWS design

The Python backend has been tested with simulated services. The [AWS SAM template](template.yaml) describes a private backend for a future deployment. No live Lambda, DynamoDB, SNS or CloudWatch resources are required for this project.

```mermaid
flowchart LR
    A[Ticket event] --> B[Python Lambda handler]
    B --> C[Validate and assign priority]
    C --> D[(DynamoDB)]
    D -->|Save succeeded| E[Handler publishes to SNS]
    E -.-> F[Optional support email]
    B --> G[CloudWatch Logs]
```

- **Store first, then notify.** A failed notification leaves the saved incident available. The handler reports the failure and logs the ticket ID so support can investigate.
- **Protect ticket history.** Conditional writes reject a conflicting update if another write already changed the history. Saving the same status twice adds no duplicate event.
- **Limit what leaves the ticket.** Alerts contain only ID, priority, category and impact. The application logs exclude requester names and descriptions.
- **Monitor the service.** The local app records ticket creation, status changes, validation failures and storage errors in `activity.log`. The AWS template sets a seven-day log retention period. An email subscription is optional and requires confirmation.

[Ticket rules](backend/tickets.py) · [Lambda and DynamoDB adapter](backend/cloud.py) · [Example request](example.json) · [AWS template](template.yaml)

## Run with Python

Use Python 3.10 or newer. The basic version needs no extra packages or AWS credentials.

```sh
git clone https://github.com/deeraj15/aws-incident-management-system.git
cd aws-incident-management-system
python server.py --open
```

On Windows, you can also double-click **Start Relay.cmd** after downloading and extracting the [source ZIP](https://github.com/deeraj15/aws-incident-management-system/archive/refs/heads/main.zip). Visit [the local queue](http://127.0.0.1:8765/) while the server is running. Press Ctrl+C to stop it.

SQLite and the rotating activity log live under `%LOCALAPPDATA%\RelayIncidentDemo` on Windows or `~/RelayIncidentDemo` on other systems. To try an empty queue in a separate directory, run `python server.py --empty --data .work/empty --port 8767`.

### Exercise the Lambda handler locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), run `uv run simulate.py` and visit [the simulator](http://127.0.0.1:8766/). The first run may download dependencies. The simulator uses dummy credentials, blocks outbound connections from the Python service and starts with an empty table. Submit the same Wi-Fi example to exercise the handler and simulated storage. Stopping the server clears this queue.

### Verify the implementation

```sh
python -m unittest discover -s tests -v
uv run --with "moto[dynamodb,sns]==5.2.7" --with "boto3==1.45.10" python tests/aws_simulation.py -v
uv run --with "cfn-lint>=1,<2" cfn-lint -r ap-south-1 -t template.yaml
```

The [seven unit tests](tests/test_tickets.py) check priority, invalid input, persistence, status history, conflicting writes and failure handling. The [integration test](tests/aws_simulation.py) checks the saved record, status update and message received by a simulated subscriber. The last command checks the template locally.

### Rebuild the browser demo

Run `python build_demo.py` and then `python -m http.server 8811 --bind 127.0.0.1 --directory .work/pages`. Open [the preview](http://127.0.0.1:8811/). The `gh-pages` branch contains only the static build.

## Scope

This is a single-user portfolio project. The browser demo has no shared backend. A production service would need user authentication, role-based access, an authenticated web API, retention policies and a query strategy for larger queues. Deploying the optional AWS template could consume credits or incur charges. None of the commands above deploy it.
