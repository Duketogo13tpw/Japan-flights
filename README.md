# Japan Flight Deals

Emails the 10 cheapest round-trip fares from Chicago (ORD) and Detroit (DTW) to Tokyo (HND/NRT) every Monday.

## Setup
1. Add these repo secrets (Settings > Secrets and variables > Actions):
   `SERPAPI_KEY`, `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, `TO_EMAIL`
2. Run the workflow once from the Actions tab ("Weekly Japan flight deals" > Run workflow).

Edit the constants at the top of `flight_deals.py` to change airports, trip length, or months searched.
