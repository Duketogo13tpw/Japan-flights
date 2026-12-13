"""Weekly Japan flight deals: ORD/DTW -> Tokyo, emailed as a digest.

Uses SerpApi's Google Flights endpoint. Env vars required:
  SERPAPI_KEY, GMAIL_ADDRESS, GMAIL_APP_PASSWORD, TO_EMAIL
"""
import os
import smtplib
import sys
from datetime import date, timedelta
from email.message import EmailMessage

import requests

ORIGINS = ["ORD", "DTW"]
DESTINATIONS = "HND,NRT"          # add ",KIX" for Osaka
TRIP_LENGTH_DAYS = 10
MONTHS_OUT = [1, 2, 3, 4, 5, 6]   # departure ~N months from today
TOP_N = 10

API_URL = "https://serpapi.com/search.json"


def departure_dates():
    """One Tuesday departure roughly N months out, for each N."""
    today = date.today()
    for m in MONTHS_OUT:
        d = today + timedelta(days=30 * m)
        d += timedelta(days=(1 - d.weekday()) % 7)  # next Tuesday
        yield d


def search(origin, out_date):
    ret_date = out_date + timedelta(days=TRIP_LENGTH_DAYS)
    params = {
        "engine": "google_flights",
        "departure_id": origin,
        "arrival_id": DESTINATIONS,
        "outbound_date": out_date.isoformat(),
        "return_date": ret_date.isoformat(),
        "currency": "USD",
        "type": 1,  # round trip
        "hl": "en",
        "api_key": os.environ["SERPAPI_KEY"],
    }
    r = requests.get(API_URL, params=params, timeout=60)
    r.raise_for_status()
    data = r.json()
    flights = (data.get("best_flights") or []) + (data.get("other_flights") or [])
    flights = [f for f in flights if "price" in f]
    if not flights:
        return None
    best = min(flights, key=lambda f: f["price"])
    legs = best["flights"]
    return {
        "origin": origin,
        "dest": legs[-1]["arrival_airport"]["id"],
        "out": out_date,
        "ret": ret_date,
        "price": best["price"],
        "airlines": ", ".join(dict.fromkeys(l["airline"] for l in legs)),
        "stops": len(legs) - 1,
        "hours": round(best.get("total_duration", 0) / 60, 1),
    }


def gather():
    results = []
    for origin in ORIGINS:
        for d in departure_dates():
            try:
                res = search(origin, d)
                if res:
                    results.append(res)
            except Exception as e:  # keep going if one search fails
                print(f"Search failed {origin} {d}: {e}", file=sys.stderr)
    return sorted(results, key=lambda r: r["price"])[:TOP_N]


def build_email(deals):
    if not deals:
        return "No fares found this week.", "<p>No fares found this week.</p>"
    text_lines, rows = [], []
    for i, d in enumerate(deals, 1):
        stops = "nonstop" if d["stops"] == 0 else f"{d['stops']} stop(s)"
        link = (
            "https://www.google.com/travel/flights?q=Flights%20from%20"
            f"{d['origin']}%20to%20{d['dest']}%20on%20{d['out']}%20through%20{d['ret']}"
        )
        text_lines.append(
            f"{i}. ${d['price']} | {d['origin']} -> {d['dest']} | "
            f"{d['out']:%b %d} - {d['ret']:%b %d} | {d['airlines']} | {stops}\n   {link}"
        )
        rows.append(
            f"<tr><td><b>${d['price']}</b></td><td>{d['origin']} → {d['dest']}</td>"
            f"<td>{d['out']:%b %d} – {d['ret']:%b %d}</td><td>{d['airlines']}</td>"
            f"<td>{stops}, {d['hours']}h</td><td><a href='{link}'>View</a></td></tr>"
        )
    html = (
        "<h3>Cheapest Japan fares this week (round trip)</h3>"
        "<table cellpadding='6' style='border-collapse:collapse'>"
        "<tr><th>Price</th><th>Route</th><th>Dates</th><th>Airline</th>"
        "<th>Stops</th><th></th></tr>" + "".join(rows) + "</table>"
        "<p style='color:#777'>Prices from Google Flights via SerpApi; "
        "confirm before booking.</p>"
    )
    return "\n".join(text_lines), html


def send(text, html):
    msg = EmailMessage()
    msg["Subject"] = "Weekly Japan flight deals (Chicago & Detroit)"
    msg["From"] = os.environ["GMAIL_ADDRESS"]
    msg["To"] = os.environ["TO_EMAIL"]
    msg.set_content(text)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(os.environ["GMAIL_ADDRESS"], os.environ["GMAIL_APP_PASSWORD"])
        s.send_message(msg)


if __name__ == "__main__":
    deals = gather()
    text, html = build_email(deals)
    send(text, html)
    print(f"Sent {len(deals)} deals.")
