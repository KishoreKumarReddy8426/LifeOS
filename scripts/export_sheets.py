import json
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from google.auth.transport.requests import AuthorizedSession
from google.oauth2.service_account import Credentials

SHEET_ID = "1NHnUz-DlmzCaFZFxY2b29feXY3jLSrZ9YbhMt0wBHpo"
SHEETS = {"daily": "Daily Tracker", "study": "Study Tracker", "podcast": "Podcast Tracker", "health": "Health Tracker", "exercise": "Exercise Tracker"}
OUTPUT = Path(__file__).resolve().parent.parent / "sheet_data.json"
SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
PUBLIC_FIELDS = {
    "daily": ["Date", "Sleep Minutes", "Sleep Hours", "Office Min"],
    "study": ["Date", "Category", "Topic", "Minutes", "Hours", "Hours.1"],
    "podcast": ["Date", "Podcast Host", "Podcast Name", "Podcast Episode", "Minutes", "Hours", "Entertainment Min", "Entertainment Hours", "Movie Name", "Language", "Year"],
    "health": ["Date", "Water (ML)", "Water (L)", "Steps", "Distance KM", "Stairs Climbed"],
    "exercise": ["Date", "Duration", "Exercise", "Category", "Set_Number", "Reps", "Duration_sec"],
}
MONTHLY_AVERAGES = {
    "daily": ["Sleep Minutes", "Sleep Hours"],
    "health": ["Water (ML)", "Water (L)", "Steps", "Distance KM", "Stairs Climbed"],
}

def parse_date(value):
    if value is None or str(value).strip() == "":
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            pass
    return None

def number(value):
    try:
        if value is None or str(value).strip() == "":
            return None
        return float(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None

def load_sheet(session, sheet_name):
    cell_range = quote("'" + sheet_name + "'!A:Z", safe="")
    url = "https://sheets.googleapis.com/v4/spreadsheets/" + SHEET_ID + "/values/" + cell_range
    response = session.get(url, params={"valueRenderOption": "FORMATTED_VALUE"}, timeout=30)
    response.raise_for_status()
    values = response.json().get("values", [])
    if not values:
        return []
    headers = [str(x).strip() for x in values[0]]
    records = []
    for row in values[1:]:
        record = {headers[i]: row[i] for i in range(min(len(headers), len(row))) if headers[i]}
        if any(str(v).strip() for v in record.values() if v is not None):
            records.append(record)
    return records

def sanitize_rows(sheet, rows):
    fields = PUBLIC_FIELDS[sheet]
    cleaned = []
    for row in rows:
        item = {key: row[key] for key in fields if key in row and row[key] not in (None, "")}
        if item.get("Date"):
            cleaned.append(item)
    if sheet not in MONTHLY_AVERAGES:
        return cleaned
    groups = defaultdict(list)
    for row in cleaned:
        parsed = parse_date(row.get("Date"))
        if parsed:
            groups[parsed.strftime("%Y-%m")].append(row)
    result = []
    for month, items in sorted(groups.items()):
        aggregate = {"Date": month + "-01"}
        for field in MONTHLY_AVERAGES[sheet]:
            vals = [number(item.get(field)) for item in items]
            vals = [value for value in vals if value is not None]
            if vals:
                aggregate[field] = round(sum(vals) / len(vals), 2)
        if sheet == "daily":
            office = [number(item.get("Office Min")) for item in items]
            office = [value for value in office if value is not None]
            if office:
                aggregate["Office Min"] = round(sum(office), 2)
        result.append(aggregate)
    return result

def main():
    secret = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not secret:
        raise SystemExit("Missing GOOGLE_SERVICE_ACCOUNT_JSON repository secret; refusing to export.")
    credentials = Credentials.from_service_account_info(json.loads(secret), scopes=SCOPES)
    session = AuthorizedSession(credentials)
    public_data = {}
    for key, sheet_name in SHEETS.items():
        raw = load_sheet(session, sheet_name)
        public_data[key] = sanitize_rows(key, raw)
        print("Prepared public " + key + " feed: " + str(len(public_data[key])) + " rows")
    OUTPUT.write_text(json.dumps(public_data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Sanitized public feed written to " + str(OUTPUT))

if __name__ == "__main__":
    main()
