# LangSmith → Microsoft Teams Webhook

Forwards LangSmith webhook events (alerts, run rules, or custom payloads) to a Microsoft Teams channel as Adaptive Cards.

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

Use a tunnel to make your local server reachable:

```bash
ngrok http 8000
```

In LangSmith, set the webhook URL to `https://<your-ngrok-url>/webhook`.

## Supported Payloads

- **Alerts** — threshold alerts (error count, latency, cost, feedback score)
- **Run Rules** — automation rules matching traced runs
- **Generic** — any JSON payload is rendered as a card
