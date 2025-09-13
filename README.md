# InvestInsight - Market Calendar Fetcher

Lightweight tools to fetch upcoming macroeconomic events from Investing.com and produce concise daily market summaries.

This repository contains two small scripts:

- `fetch_calendar.py` — downloads Investing.com's economic calendar (HTML) for configured countries/time ranges and writes `market_calendar.csv`.
- `market_summary.py` — reads `market_calendar.csv` and turns events into short JSON summaries using an LLM (optional, requires Google Gemini API credentials).

## Highlights

- Fetch economic calendar events for selected countries and time ranges.
- Parse and export a CSV suitable for downstream analysis or automation.
- Lightweight prompt-based summarization (needs `GEMINI_API_KEY` and `google-genai` package).

## Requirements

- Python 3.9+
- See `requirements.txt` for the minimal pinned dependencies.

## Quick start

1. Clone and enter the repo:

```bash
git clone https://github.com/yourusername/investinsight.git
cd investinsight
```

2. Create and activate a virtualenv (recommended):

```bash
python -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Fetch the upcoming calendar and produce `market_calendar.csv`:

```bash
python fetch_calendar.py
```

5. (Optional) Produce short market summaries with Gemini:

```bash
export GEMINI_API_KEY="your_api_key"
export GEMINI_MODEL="gemini-2.0-flash-lite"  # or your preferred model
python market_summary.py
```

Notes: `market_summary.py` uses `google-genai`. Ensure `GEMINI_API_KEY` is set in the environment if you want to run summarization.

## Configuration

- Edit `fetch_calendar.py` to change which countries or time window are requested. The script exposes basic CLI flags for common options.
- `market_summary.py` accepts an input CSV path via CLI flags as well.

## Files

- `fetch_calendar.py` — fetch and export CSV
- `market_summary.py` — generate short LLM summaries from CSV (optional)
- `market_calendar.csv` — sample output (gitignored)

## Contributing

Contributions are welcome. See `CONTRIBUTING.md` for small guidelines.

## License

MIT License — see `LICENSE`
