# AU Trade Radar — Australian import market intelligence
Cecilia Yao | Supply chain × data analytics portfolio.

[Open the app](https://cecilia-yao1011.github.io/cecilia-yao1011/projects/au-trade-radar/).

A decision-support prototype for Australian imports of electronics, AI-related hardware and clean-energy equipment. No simulated market observations.

## Features
- Eight HS 6-digit commodity groups, UN Comtrade world-to-Australia monthly import values in USD and previous-month growth.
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
