import argparse
import csv
import json
import sys
from typing import List, Dict

import requests
from bs4 import BeautifulSoup


DEFAULT_URL = "https://www.investing.com/economic-calendar/Service/getCalendarFilteredData"


def fetch_calendar(url: str, payload: dict, headers: dict) -> str:
    """Send POST request and return HTML content field from the JSON response.

    Raises RuntimeError on network or unexpected response.
    """
    resp = requests.post(url, data=payload, headers=headers, timeout=20)
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to fetch data. Status code: {resp.status_code}")
    try:
        data = resp.json()
    except json.JSONDecodeError:
        raise RuntimeError("Response is not valid JSON")
    html_content = data.get("data")
    if not html_content:
        raise RuntimeError("No HTML content in response")
    return html_content


def parse_calendar(html_content: str) -> List[Dict[str, str]]:
    """Parse Investing.com calendar HTML fragment and return list of events.

    Each event is a dict with keys: date, time, country, event, impact, actual, forecast, previous
    """
    soup = BeautifulSoup(html_content, "html.parser")
    events: List[Dict[str, str]] = []
    current_date = ""
    for row in soup.find_all("tr"):
        date_td = row.find("td", class_="theDay")
        if date_td:
            current_date = date_td.get_text(strip=True)
        classes = row.get("class") or []
        if "js-event-item" in classes:
            def get_text(cls_name):
                td = row.find("td", class_=cls_name)
                return td.get_text(strip=True) if td else ""

            time = get_text("time")
            country = get_text("flagCur")
            event_name = get_text("event")
            sentiment_td = row.find("td", class_="sentiment")
            impact = sentiment_td.get("title", "") if sentiment_td else ""
            actual = get_text("act")
            forecast = get_text("fore")
            previous = get_text("prev")

            events.append(
                {
                    "date": current_date,
                    "time": time,
                    "country": country,
                    "event": event_name,
                    "impact": impact,
                    "actual": actual,
                    "forecast": forecast,
                    "previous": previous,
                }
            )
    return events


def save_csv(path: str, events: List[Dict[str, str]]):
    fieldnames = ["date", "time", "country", "event", "impact", "actual", "forecast", "previous"]
    with open(path, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for ev in events:
            writer.writerow(ev)


def main():
    parser = argparse.ArgumentParser(description="Fetch Investing.com economic calendar and save to CSV")
    parser.add_argument("--out", default="market_calendar.csv", help="Output CSV path")
    parser.add_argument("--countries", nargs="*", default=["37", "5"], help="Country IDs to fetch (Investing.com internal IDs). Default: China and US")
    parser.add_argument("--next-week", dest="tab", action="store_const", const="nextWeek", default="nextWeek", help="Fetch next week (default)")
    args = parser.parse_args()

    payload = {
        "country[]": args.countries,
        "timeZone": "28",
        "timeFilter": "timeRemain",
        "currentTab": args.tab,
        "submitFilters": "1",
        "limit_from": "0",
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.6 Safari/605.1.15",
        "Referer": "https://www.investing.com/economic-calendar/",
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded",
    }

    try:
        html = fetch_calendar(DEFAULT_URL, payload, headers)
        events = parse_calendar(html)
        if not events:
            print("No events parsed from the response.")
            sys.exit(0)
        save_csv(args.out, events)
        print(f"Data saved to {args.out}")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
