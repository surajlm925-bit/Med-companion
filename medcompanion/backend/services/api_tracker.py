import json
import os
from datetime import date
from pathlib import Path


TRACKER_FILE = Path("api_usage.json")


def log_api_call(
    model: str,
    input_tokens: int,
    output_tokens: int
) -> None:
    """
    Track daily OpenAI API usage and estimated cost.
    Saves to api_usage.json in project root.
    """
    today = str(date.today())
    
    data = {}
    if TRACKER_FILE.exists():
        try:
            data = json.loads(TRACKER_FILE.read_text())
        except json.JSONDecodeError:
            data = {}
    
    if today not in data:
        data[today] = {
            "calls": 0,
            "input_tokens": 0,
            "output_tokens": 0,
            "est_cost_usd": 0.0
        }
    
    data[today]["calls"] += 1
    data[today]["input_tokens"] += input_tokens
    data[today]["output_tokens"] += output_tokens
    
    # GPT-4o-mini pricing as of March 2026
    input_cost = input_tokens * 0.15 / 1_000_000
    output_cost = output_tokens * 0.60 / 1_000_000
    data[today]["est_cost_usd"] += round(input_cost + output_cost, 6)
    data[today]["est_cost_usd"] = round(data[today]["est_cost_usd"], 4)
    
    TRACKER_FILE.write_text(json.dumps(data, indent=2))
    
    # Warn if daily spend exceeds $1
    if data[today]["est_cost_usd"] > 1.0:
        print(f"WARNING: Daily API cost exceeded $1.00: ${data[today]['est_cost_usd']:.2f}")


def get_today_usage() -> dict:
    """Get today's API usage stats."""
    today = str(date.today())
    if TRACKER_FILE.exists():
        try:
            data = json.loads(TRACKER_FILE.read_text())
            return data.get(today, {
                "calls": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "est_cost_usd": 0.0
            })
        except json.JSONDecodeError:
            pass
    return {
        "calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "est_cost_usd": 0.0
    }
