import os
import json
import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, Request

load_dotenv()

app = FastAPI()

TEAMS_WEBHOOK_URL = os.environ.get("TEAMS_WEBHOOK_URL")

ALERT_FIELDS = [
    ("alert_rule_name", "Alert"),
    ("alert_rule_attribute", "Attribute"),
    ("triggered_metric_value", "Value"),
    ("triggered_threshold", "Threshold"),
    ("alert_rule_type", "Type"),
    ("project_name", "Project"),
    ("timestamp", "Triggered At"),
]

RUN_RULE_FIELDS = [
    ("rule_id", "Rule ID"),
    ("start_time", "Start"),
    ("end_time", "End"),
]


def is_alert_payload(payload: dict) -> bool:
    return "alert_rule_name" in payload


def is_run_rule_payload(payload: dict) -> bool:
    return "runs" in payload


def format_alert(payload: dict) -> dict:
    attr = payload.get("alert_rule_attribute", "")
    value = payload.get("triggered_metric_value", "")
    threshold = payload.get("triggered_threshold", "")
    has_error = attr == "error_count" or (
        isinstance(value, (int, float)) and isinstance(threshold, (int, float)) and value > threshold
    )
    status_icon = "❌" if has_error else "⚠️"

    title = payload.get("alert_rule_name", "LangSmith Alert")

    facts = []
    for key, label in ALERT_FIELDS:
        val = payload.get(key)
        if val is not None:
            facts.append({"title": label, "value": str(val)})

    custom_keys = {k for k, _ in ALERT_FIELDS}
    custom_keys.add("alert_rule_id")
    for key, val in payload.items():
        if key not in custom_keys and val is not None and val != {} and val != []:
            facts.append({"title": key, "value": str(val)[:200]})

    body = [
        {
            "type": "TextBlock",
            "text": f"{status_icon} {title}",
            "weight": "Bolder",
            "size": "Medium",
        },
        {"type": "FactSet", "facts": facts[:12]},
    ]

    return build_card(body)


def format_run_rule(payload: dict) -> dict:
    runs = payload.get("runs", [])
    run_count = len(runs)

    facts = []
    for key, label in RUN_RULE_FIELDS:
        val = payload.get(key)
        if val is not None:
            facts.append({"title": label, "value": str(val)})
    facts.append({"title": "Matched Runs", "value": str(run_count)})

    body = [
        {
            "type": "TextBlock",
            "text": f"🔔 LangSmith Run Rule Triggered",
            "weight": "Bolder",
            "size": "Medium",
        },
        {"type": "FactSet", "facts": facts},
    ]

    for run in runs[:3]:
        run_facts = []
        for field in ["id", "name", "run_type", "status"]:
            val = run.get(field)
            if val:
                run_facts.append({"title": field, "value": str(val)[:100]})

        if run.get("error"):
            run_facts.append({"title": "error", "value": str(run["error"])[:200]})

        if run.get("total_tokens"):
            run_facts.append({"title": "tokens", "value": str(run["total_tokens"])})

        body.append({"type": "TextBlock", "text": f"**Run: {run.get('name', run.get('id', 'unknown'))}**", "weight": "Bolder", "separator": True, "wrap": True})
        body.append({"type": "FactSet", "facts": run_facts})

        for field in ["inputs", "outputs"]:
            data = run.get(field)
            if isinstance(data, dict):
                msgs = data.get("messages", [])
                for msg in msgs[-2:]:
                    role = msg.get("role", "unknown") if isinstance(msg, dict) else ""
                    content = msg.get("content", "") if isinstance(msg, dict) else str(msg)
                    if content:
                        body.append({"type": "TextBlock", "text": f"**{role.title()}:** {content[:500]}", "wrap": True})

    if run_count > 3:
        body.append({"type": "TextBlock", "text": f"_...and {run_count - 3} more runs_", "isSubtle": True, "wrap": True})

    return build_card(body)


def format_generic(payload: dict) -> dict:
    facts = []
    nested = {}
    for key, val in payload.items():
        if val is None or val == {} or val == []:
            continue
        if isinstance(val, (dict, list)):
            nested[key] = val
        else:
            facts.append({"title": key, "value": str(val)[:200]})

    body = [
        {
            "type": "TextBlock",
            "text": "🔔 LangSmith Event",
            "weight": "Bolder",
            "size": "Medium",
        },
    ]

    if facts:
        body.append({"type": "FactSet", "facts": facts[:12]})

    for key, val in nested.items():
        preview = json.dumps(val, indent=2)[:300]
        body.append({"type": "TextBlock", "text": f"**{key}:**", "weight": "Bolder", "separator": True, "wrap": True})
        body.append({"type": "TextBlock", "text": f"```{preview}```", "wrap": True, "fontType": "Monospace"})

    return build_card(body)


def build_card(body: list) -> dict:
    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.4",
                    "body": body,
                },
            }
        ],
    }


def format_teams_message(payload: dict) -> dict:
    if is_alert_payload(payload):
        return format_alert(payload)
    elif is_run_rule_payload(payload):
        return format_run_rule(payload)
    else:
        return format_generic(payload)


@app.post("/webhook")
async def handle_webhook(request: Request):
    body = await request.body()
    if not body:
        return {"status": "ok"}

    payload = json.loads(body)
    card = format_teams_message(payload)

    print("\n--- Received LangSmith webhook ---")
    print(json.dumps(card, indent=2))

    if not TEAMS_WEBHOOK_URL:
        print("⚠️  TEAMS_WEBHOOK_URL not set — message logged only")
        return {"status": "logged"}

    async with httpx.AsyncClient() as client:
        resp = await client.post(TEAMS_WEBHOOK_URL, json=card)
        print(f"Teams response: {resp.status_code} {resp.text}")

    return {"status": "sent", "teams_status_code": resp.status_code}
