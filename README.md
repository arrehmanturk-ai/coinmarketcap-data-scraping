# 💰 CoinMarketCap Data Scraping

A Python project that scrapes live cryptocurrency data from [CoinMarketCap.com](https://coinmarketcap.com) — the leading crypto data aggregator. Extracts price, market cap, volume, and ranking data for the top cryptocurrencies and saves it to CSV for analysis.

---

## What It Does

- Scrapes the top N cryptocurrencies from CoinMarketCap
- Extracts key market metrics for each coin
- Structures and cleans the data with pandas
- Exports results to CSV

---

## Data Extracted

| Field | Description |
|---|---|
| `rank` | CoinMarketCap ranking |
| `name` | Cryptocurrency name |
| `symbol` | Ticker symbol (e.g. BTC, ETH) |
| `price_usd` | Current price in USD |
| `market_cap_usd` | Total market capitalisation |
| `volume_24h` | 24-hour trading volume |
| `change_1h` | % price change in last 1 hour |
| `change_24h` | % price change in last 24 hours |
| `change_7d` | % price change in last 7 days |

---

## Project Structure

```
coinmarketcap-data-scraping/
├── scraper.ipynb                  # Main scraping script
├── crypto_data.csv             # Scraped output
├── requirements.txt
└── README.md
```

---

## Tech Stack

| Tool | Purpose |
|---|---|
| `Python` | Core scripting |
| `requests` | HTTP requests |
| `BeautifulSoup` | HTML parsing |
| `pandas` | Data structuring and CSV export |

---

## Setup & Run

```bash
# Install dependencies
pip install requests beautifulsoup4 pandas

# Run the scraper
python scraper.py
```

Output is saved to `crypto_data.csv`.

---

## Notes

- CoinMarketCap renders some content via JavaScript; if scraping fails, consider using their free API as an alternative
- Data reflects live market conditions at the time of scraping
- Always check CoinMarketCap's terms of service before scraping at scale
