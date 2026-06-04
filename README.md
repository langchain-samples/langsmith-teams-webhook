# LangSmith → Microsoft Teams Webhook

Forwards LangSmith webhook events (alerts, run rules, or custom payloads) to a Microsoft Teams channel as Adaptive Cards.

<img width="859" height="266" alt="Screenshot 2026-06-04 at 2 15 46 PM" src="https://github.com/user-attachments/assets/91298ed9-b36b-4056-ab94-eb8797083e83" />


## Setup

```bash
cp .env.example .env
# Edit .env with your Teams webhook URL
uv run uvicorn app:app --port 8000
```

## Teams Webhook URL

Create a webhook in Teams via **Power Automate → "When a Teams webhook request is received"** and paste the generated URL into `.env`.

See [Microsoft's guide to creating incoming webhooks](https://learn.microsoft.com/en-us/microsoftteams/platform/webhooks-and-connectors/how-to/add-incoming-webhook) for detailed setup instructions.

## Exposing for LangSmith

Use a tunnel to make your local server reachable for local testing:

```bash
ngrok http 8000
```

In LangSmith, set the webhook URL to `https://<your-ngrok-url>/webhook`.

## Supported Payloads

- **Alerts** — threshold alerts (error count, latency, cost, feedback score)
- **Run Rules** — automation rules matching traced runs
- **Generic** — any JSON payload is rendered as a card
