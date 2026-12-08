# eBay → Vinted Deal Finder

A local Streamlit application that searches eBay UK through the official Browse API and ranks possible clothing resale opportunities. It does not scrape eBay pages, buy items, or create Vinted listings.

## Important limitations

- Vinted does not provide a generally available public API for completed-sale comps. This app does **not** scrape Vinted or claim asking prices are sold prices.
- The initial resale values are only the target assumptions supplied by the user. They are not verified market data. Replace them with your own researched comparable prices in the dashboard.
- Current version assumes zero Vinted seller fees. Add any applicable transaction, promotion, cleaning, repair, packaging or other costs in the dashboard before relying on a profit estimate.
- Shipping costs missing from eBay API results are treated as £0 and therefore may make a deal look better than it is. Verify each listing's delivery charge manually.
- The deal score is a simple prioritisation heuristic, not a prediction or authentication result.
- eBay API access, marketplace availability and usage limits depend on your developer account and eBay's current terms.

## Requirements

- Python 3.10+
- eBay Developer account with production (or sandbox) application credentials
- Browse API access enabled for your application

## Setup (macOS)

```bash
cd ebay_vinted_deal_finder
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and add:
- `EBAY_CLIENT_ID`: your eBay App ID (Client ID)
- `EBAY_CLIENT_SECRET`: your Cert ID (Client Secret)
- `EBAY_ENV`: `production` or `sandbox`

Do not share your credentials or commit `.env` to Git.

## Get eBay API credentials

1. Sign in to the eBay Developers Program at https://developer.ebay.com/.
2. Open **Application Keys**.
3. Create or select an application keyset.
4. Copy the App ID (Client ID) and Cert ID (Client Secret).
5. Ensure your app has access to the Buy Browse API and review the current Browse API documentation and marketplace requirements.
6. Use production credentials for live eBay listings. Sandbox generally contains test data, not real bargains.

This application uses the OAuth 2.0 client-credentials grant and the application scope `https://api.ebay.com/oauth/api_scope`. No user sign-in is needed for public search.

## Run

```bash
streamlit run app.py
```

Open the local address Streamlit prints (usually http://localhost:8501).

## Project layout

```text
app.py
src/
  config.py       # Target categories and search keywords
  ebay_api.py     # OAuth and Browse API calls
  scanner.py      # Multi-keyword scan and normalisation
  db.py           # SQLite storage
  vinted_prices.py# Editable resale assumptions
  profit.py       # Profit, ROI and heuristic score
```

## Scanning cadence

Use the manual Scan button initially. The Browse API has quotas and rate limits. Do not run a 5-minute loop until you have checked your account's quota and eBay terms. For unattended scheduling, run this app on a machine that stays awake and add a scheduler only after setting a conservative interval and handling API limits.

## Data and privacy

Listings are stored in `deals.db` in this project folder. API credentials stay in `.env`. Delete the database file to clear local listing history.

## Before buying any deal

Open the eBay listing, verify the item is still available, check postage, inspect photos and condition, assess authenticity, and compare like-for-like Vinted listings. The app is decision support, not a guarantee of resale value or profit.
