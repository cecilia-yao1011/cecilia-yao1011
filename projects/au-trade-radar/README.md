# AU Trade Radar — Australian import market intelligence
Cecilia Yao | Supply chain × data analytics portfolio.

[Open the app](https://cecilia-yao1011.github.io/cecilia-yao1011/projects/au-trade-radar/).

A decision-support prototype for Australian imports of electronics, AI-related hardware and clean-energy equipment. No simulated market observations.

## Features
- Twelve HS 6-digit commodity groups, UN Comtrade world-to-Australia monthly import values in USD and previous-month growth.
- Australia Google Trends Trending Now RSS, keyword-matched against a transparent product catalogue. A zero match is not zero demand; the feed only reports breakout searches and no match is invented.
- ABS International Trade in Goods Table 13b, five years of broader SITC 3-digit monthly original customs-value history in million AUD. Each product is mapped to a broad contextual group, not a measured product-level demand series.
- One- and three-month forecasts, seasonal-naive vs trailing 3-month mean selected via twelve expanding one-step backtests (WAPE); error bands are descriptive absolute-error quantiles, not calibrated probabilities. Short-horizon accuracy may differ.
- Audience hypotheses based on plausible product use cases, not observed age, income, conversion or gender statistics. Sources do not provide those details.
- Interactive ranking, category/search filter, selected product drill-down, forecast horizon, and hypothetical landed-cost/margin calculator. No actual cost or tax advice is supplied.

## Data provenance
- [UN Comtrade public preview API](https://comtrade.un.org/en/api-docs), reporter 36, partner 0 (world), imports M, customs C00, all transport, HS as reported, primaryValue USD. Does not measure retail sales. Coverage is only the tracked codes. The categories include non-AI and non-renewable products; e.g., processing units are not exclusively AI servers. Source API may be delayed, estimated, limited, or revised.
- [Australian Bureau of Statistics, International Trade in Goods](https://www.abs.gov.au/statistics/economy/international-trade/international-trade-goods/latest-release), Table 13b, original customs value. ABS data attribution: Australian Bureau of Statistics, International Trade in Goods, Table 13b. Source workbook link stored in snapshot. Different classifications and currencies must not be directly compared.
- [Google Trends](https://support.google.com/trends/answer/3076011), Australia Trending Now RSS. Approximate traffic buckets and matching titles only; not overall search volume, sales, or consumer demographics.
- Product catalogue classification and keyword mappings are analyst-selected approximations. Validate actual SKU classification and market with relevant customs and market research.

## Reproducible
```bash
pip install 'openpyxl>=3.1,<4'
python -m unittest test_collect -v
python collect.py --trade
python -m http.server 8000
```
Open http://localhost:8000. Use `python collect.py` for RSS-only refresh.
The GitHub workflow requests a refresh every 30 minutes and checks official trade data once daily. Scheduled jobs may be delayed, disabled, or fail. The browser polls the raw public GitHub JSON every five minutes and can check manually. If raw access fails, it loads the static deployed snapshot. Source timestamps and errors are visible; failed updates retain previous successful records. No API keys or private customer records are committed. GitHub Pages stays branch-based; raw data is used so bot commits need not redeploy the site on every refresh.

## Limitations
A real-time retail sales leaderboard, measured audience segmentation, and SKU sales forecasting require authorized marketplace/advertising/order data. No claims of that access are made. This is a market intelligence MVP, not a commercial inventory execution system or purchasing recommendation engine.

## Electronics components and clean energy focus (v1.1)
The tracked catalogue now prioritizes seven electronic component groups (processors/controllers, memory ICs, other ICs, transistors, bare PCBs, multilayer ceramic capacitors, plugs/sockets) plus five related computing and clean-energy groups. The app opens on the component category; selecting all shows all twelve. These are broad HS categories, not specific MPNs or AI-only trade.

Procurement channels are external search links: DigiKey Australia, Mouser Australia, element14 Australia, eBay Australia (active and sold), Solar Juice, AC Solar Warehouse and Tradezone. Enter a part number to generate concurrent research links. No seller listing/transaction records, private trade quotes, or distributor market share are claimed. DigiKey, Mouser and element14 have official interfaces, but require authorization before automated data can be fetched. Vendor terms must be checked before any public data republication.

The Australian Clean Energy Regulator (CER) public small-scale installation postcode data is checked with the daily trade refresh. Source: https://cer.gov.au/markets/reports-and-data/small-scale-installation-postcode-data. Counts are registered systems, not sales, installed stock or unique households, and the 12-month certificate creation period means recent observations are incomplete. The solar battery program starts July 2025. The app shows annual battery registrations by state and annual solar PV registrations as separate demand evidence.

## Live Mouser lookup (local only)
The basic Mouser Search API integration is implemented in `mouser_lookup.py`. It supports a single Mouser part-number or keyword search (including manufacturer model terms) and displays vendor-provided part descriptions, manufacturer, availability, lead time, minimum quantity, price breaks and product/datasheet links as returned. It does not place orders, scrape pages, cache, log, prefetch or persist data. The server binds to loopback only and the browser receives no API key. The public GitHub Pages site continues to link out while credentials are pending.

1. Create or sign in to a MyMouser account and [request Search API access](https://my.mouser.com/en/apihome/). Read the [API terms](https://au.mouser.com/en/apiterms/). An approved key and permitted use are required.
2. Clone/download this repository locally. In Terminal, change into `projects/au-trade-radar`.
3. Run `python3 mouser_lookup.py`. Paste your approved key at the hidden terminal prompt (never into the repository, a public web page, or chat).
4. Open `http://127.0.0.1:8766` on the same device. Search a part, e.g. STM32F103C8T6. Stop the process with Ctrl+C when done.

The vendor terms restrict recording, caching, prefetching and bulk downloading content (including data snapshots). For that reason the scheduled public-data refresh **does not call Mouser**, regardless of whether a key exists. API output is displayed only on demand in the local session and not committed to GitHub or published as artifacts. Currency is shown exactly as returned by Mouser, rather than assuming AUD. Always verify quotes and supplier terms directly.

Validation: `python -m unittest test_collect test_mouser -v` (fixture-based checks, no real API call); the scheduled job runs these tests and refreshes public sources only. Actual vendor integration remains unverified until an approved API key is supplied. No secret is required for the public-data workflow.
