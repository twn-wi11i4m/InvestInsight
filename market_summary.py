import argparse
import json
import os
import sys
import time
from typing import Dict, List

try:
    import google.genai as genai
except Exception:
    genai = None  # Optional dependency for summarization


def county_code(currency_str: str) -> str:
    """Extract a short country code from currency/country string.

    This is a best-effort function and contains a few common special cases.
    """
    if not currency_str or len(currency_str) < 2:
        return "Unknown"
    special_cases = {"USD": "US", "EUR": "EU", "CNY": "CN"}
    if currency_str in special_cases:
        return special_cases[currency_str]
    return currency_str[:2]


def generate_prompt(date: str, events: List[Dict[str, str]]) -> str | None:
    """Build a concise prompt for the LLM focusing on important events for a date.

    Returns None if there are no events to summarize.
    """
    important_events: List[Dict[str, str]] = []
    keywords = ["FOMC", "Fed Interest Rate", "NFP", "GDP", "Inflation", "Unemployment"]
    for event in events:
        impact = event.get("impact", "")
        event_name = event.get("event", "")
        if (
            "High Volatility Expected" in impact
            or "Moderate Volatility Expected" in impact
            or any(kw in event_name for kw in keywords)
        ):
            important_events.append(event)

    important_events = [e for e in important_events if e.get("forecast") and e["forecast"].strip()]

    if not important_events:
        # Fallback: choose events with forecast and highest diff between previous and forecast
        def get_diff(ev: Dict[str, str]) -> float:
            prev = ev.get("previous", "")
            fore = ev.get("forecast", "")
            try:
                p = float(prev.replace("%", "").replace(",", "").strip())
                f = float(fore.replace("%", "").replace(",", "").strip())
                return abs(p - f)
            except Exception:
                return 0.0

        candidates = [e for e in events if e.get("forecast") and e["forecast"].strip()]
        if candidates:
            candidates.sort(key=get_diff, reverse=True)
            important_events = candidates[:4]
        elif events:
            important_events = [events[0]]

    if not important_events:
        return None

    prompt_lines = [
        f"You are an AI financial analyst. Generate a JSON object summarizing the key upcoming market events for {date}.",
        'Respond ONLY with valid JSON having keys: "date" and "events". Each event: country, headline, explanation.'
    ]

    for ev in important_events:
        if ev.get("forecast") and ev["forecast"].strip():
            prompt_lines.append(
                f"Event: {ev['event']} ({county_code(ev['country'])}), Previous: {ev.get('previous','')}, Forecast: {ev['forecast']}"
            )
        else:
            prompt_lines.append(f"Event: {ev['event']} ({county_code(ev['country'])}), Previous: {ev.get('previous','')}")

    return "\n".join(prompt_lines)


def load_events(csv_path: str) -> Dict[str, List[Dict[str, str]]]:
    import csv

    events_by_date: Dict[str, List[Dict[str, str]]] = {}
    with open(csv_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            date = row.get("date", "")
            events_by_date.setdefault(date, []).append(row)
    return events_by_date


def summarize_with_gemini(prompt: str, model: str):
    if genai is None:
        raise RuntimeError("google-genai is not installed")
    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config={"response_mime_type": "application/json", "temperature": 0.2},
    )
    return response


def main():
    parser = argparse.ArgumentParser(description="Summarize market_calendar.csv using an LLM (optional)")
    parser.add_argument("--csv", default="market_calendar.csv", help="Path to calendar CSV")
    parser.add_argument("--model", default=os.getenv("GEMINI_MODEL"), help="Gemini model name (env GEMINI_MODEL or pass here)")
    parser.add_argument("--dry", action="store_true", help="Print prompts only (no API calls)")
    args = parser.parse_args()

    if not os.path.exists(args.csv):
        print(f"CSV not found: {args.csv}")
        sys.exit(1)

    events_by_date = load_events(args.csv)

    for date, events in events_by_date.items():
        prompt = generate_prompt(date, events)
        if not prompt:
            print(f"No important events for {date}\n")
            continue

        if args.dry or not args.model:
            print(f"PROMPT for {date}:\n{prompt}\n")
            continue

        try:
            resp = summarize_with_gemini(prompt, args.model)
            data = json.loads(resp.text)
            print(f"**{data['date']}**")
            for ev in data.get("events", []):
                print(f"*   [{ev['country']}] {ev['headline']} : {ev['explanation']}")
            print("\n")
        except Exception as e:
            print(f"API error for {date}: {e}\n")
        time.sleep(1)


if __name__ == "__main__":
    main()
