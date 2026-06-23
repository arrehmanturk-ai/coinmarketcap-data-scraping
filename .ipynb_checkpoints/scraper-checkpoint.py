"""
💰 CoinMarketCap Data Scraper
Fetches top cryptocurrency data from CoinMarketCap and exports to CSV.

CoinMarketCap renders its tables via JavaScript, so direct HTML scraping
with requests+BeautifulSoup won't work.  Instead we call the same internal
REST API the browser calls — no API key required for basic listing data.

Usage:
    python scraper.py                   # top 100 coins (default)
    python scraper.py --top 200
    python scraper.py --top 50 --output coins.csv
"""

import argparse
import logging
import time
from typing import Optional

import pandas as pd
import requests

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── Constants ─────────────────────────────────────────────────────────────────
CMC_API = "https://api.coinmarketcap.com/data-api/v3/cryptocurrency/listing"

# Mimic a real browser request so CoinMarketCap doesn't block us
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept":          "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer":         "https://coinmarketcap.com/",
    "Origin":          "https://coinmarketcap.com",
}


# ── Fetching ──────────────────────────────────────────────────────────────────
def fetch_batch(start: int = 1, limit: int = 100) -> list[dict]:
    """
    Fetch one page of cryptocurrency listings from the CMC internal API.

    Args:
        start: Rank to begin from (1-indexed).
        limit: Number of coins per request (max 100).

    Returns:
        List of raw coin dicts, empty list on any error.
    """
    params = {
        "start":      start,
        "limit":      limit,
        "sortBy":     "market_cap",
        "sortType":   "desc",
        "convert":    "USD",
        "cryptoType": "all",
        "tagType":    "all",
        "audited":    "false",
        "aux":        (
            "ath,atl,high24h,low24h,num_market_pairs,cmc_rank,"
            "date_added,max_supply,circulating_supply,total_supply,"
            "volume_7d,volume_30d,is_active"
        ),
    }
    try:
        resp = requests.get(CMC_API, headers=HEADERS, params=params, timeout=20)
        resp.raise_for_status()
        data = resp.json()
        coins = data.get("data", {}).get("cryptoCurrencyList", [])
        logger.debug(f"  API returned {len(coins)} coins (start={start})")
        return coins
    except requests.RequestException as exc:
        logger.error(f"Request error (start={start}): {exc}")
        return []
    except (KeyError, ValueError) as exc:
        logger.error(f"JSON parse error: {exc}")
        return []


# ── Parsing ───────────────────────────────────────────────────────────────────
def parse_coin(raw: dict) -> Optional[dict]:
    """Flatten a raw coin dict into our target schema."""
    try:
        quotes  = raw.get("quotes", [])
        usd     = next((q for q in quotes if q.get("name") == "USD"), {})

        return {
            "rank":           raw.get("cmcRank"),
            "name":           raw.get("name"),
            "symbol":         raw.get("symbol"),
            "price_usd":      usd.get("price"),
            "market_cap_usd": usd.get("marketCap"),
            "volume_24h":     usd.get("volume24h"),
            "change_1h":      usd.get("percentChange1h"),
            "change_24h":     usd.get("percentChange24h"),
            "change_7d":      usd.get("percentChange7d"),
            "circulating_supply": raw.get("circulatingSupply"),
            "max_supply":         raw.get("maxSupply"),
            "date_added":         raw.get("dateAdded", "")[:10],  # ISO date only
        }
    except Exception as exc:
        logger.debug(f"parse_coin error for {raw.get('name','?')}: {exc}")
        return None


# ── Cleaning ──────────────────────────────────────────────────────────────────
def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Convert dtypes and round float columns."""
    df = df.copy()

    numeric_cols = ["price_usd", "market_cap_usd", "volume_24h",
                    "change_1h", "change_24h", "change_7d"]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Sensible decimal places
    df["price_usd"]      = df["price_usd"].round(6)
    df["market_cap_usd"] = df["market_cap_usd"].round(2)
    df["volume_24h"]     = df["volume_24h"].round(2)
    df[["change_1h", "change_24h", "change_7d"]] = (
        df[["change_1h", "change_24h", "change_7d"]].round(2)
    )

    df.sort_values("rank", inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


# ── Main scraper ──────────────────────────────────────────────────────────────
def scrape(top_n: int = 100, output_file: str = "crypto_data.csv") -> Optional[pd.DataFrame]:
    """
    Scrape the top N coins from CoinMarketCap.

    Args:
        top_n:       Total number of coins to fetch.
        output_file: CSV path to write results to.

    Returns:
        Cleaned DataFrame, or None on failure.
    """
    all_coins: list[dict] = []
    batch_size = 100

    for start in range(1, top_n + 1, batch_size):
        limit = min(batch_size, top_n - start + 1)
        logger.info(f"Fetching coins {start} – {start + limit - 1} …")

        batch = fetch_batch(start=start, limit=limit)
        for raw in batch:
            parsed = parse_coin(raw)
            if parsed:
                all_coins.append(parsed)

        if start + limit <= top_n:
            logger.info("  ⏱  Sleeping 2 s before next batch …")
            time.sleep(2)

    if not all_coins:
        logger.error(
            "No data fetched.\n"
            "CoinMarketCap may have updated their API.\n"
            "Alternative: use https://coinmarketcap.com/api/ (free tier, API key required)."
        )
        return None

    df = pd.DataFrame(all_coins)
    df = clean_data(df)

    df.to_csv(output_file, index=False, encoding="utf-8")
    logger.info(f"\n✅  Done!  {len(df)} coins → '{output_file}'")

    print("\n── Top 10 ──")
    print(df.head(10)[["rank","name","symbol","price_usd","market_cap_usd","change_24h"]].to_string(index=False))

    return df


# ── CLI ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape top N cryptocurrencies from CoinMarketCap")
    parser.add_argument("--top",    type=int, default=100,              help="Number of coins to fetch (default 100)")
    parser.add_argument("--output", type=str, default="crypto_data.csv", help="Output CSV filename")
    args = parser.parse_args()

    scrape(top_n=args.top, output_file=args.output)
