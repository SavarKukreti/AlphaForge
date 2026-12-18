# AlphaForge

**A local research terminal for Indian equities.** Explore daily NSE prices, screen companies against sector-specific rules, and inspect the calculations behind each score.

Built with Python, FastAPI, SQLite and browser-native JavaScript. The daily market view works without a brokerage account, API key or manual upload.

![AlphaForge sector explorer with fictional defence and aerospace candidates](docs/images/screening.png)

## Start exploring

- **Market** checks a community mirror for daily NSE reports. Filter by symbol, industry, price, volume and daily change.
- **Sector explorer** highlights industry moves. Select **Financial screens & demo → Explore demo** to try the 54 research profiles without preparing a file.
- **Query lab** lets you edit screening rules. Select a company to inspect missing inputs, failed checks and the score breakdown.
- **Valuation lab** models how profit growth, dilution and exit multiples affect a scenario.
- **Stock analyst** saves a filtered snapshot locally. Optional OpenAI analysis can interpret a research question and apply filters across the selection.

![Fictional company research record showing scores and individual rule checks](docs/images/research.png)

Both screenshots use fictional records. Daily prices can be delayed, and the financial screens require additional inputs. Scores are research aids, not investment advice.

## Quick start

Install Python 3.10 or newer and clone the project.

```sh
git clone https://github.com/SavarKukreti/AlphaForge.git
cd AlphaForge
```

### macOS or Linux

```sh
chmod +x run.sh
./run.sh
```

Open http://127.0.0.1:8000 in your browser. Stop with Ctrl+C. First run downloads dependencies from PyPI. On later runs you can use `.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000`.

### Windows (PowerShell)

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

## Privacy and data flow

Keep the server bound to localhost. It has no login system. The SQLite database stores local imports, saved screens, queries and cached prices. The repository excludes the database, local environment files and personal CSV exports. Review staged changes before sharing.

The market worker contacts GitHub for public files. Upstox receives the requested instrument when you use its authenticated endpoints. Optional OpenAI analysis sends the question and selected market data as described below. Keep keys in server environment variables and out of source files, screenshots and issue reports.

## Screening methodology

- 54 named subsectors grouped into shared business archetypes, with some specialist overrides; three editable strategies per subsector. These are heuristic research templates, not calibrated strategies or independently designed models for every sector.
- Sector results show 10 qualifying records per page. Top 100 shows up to 100 qualified companies overall. Overall score comparison is provisional, not empirically calibrated across sectors.
- Strict conventional-company screen checks all three annual revenue, profit and EPS growth rates from four positive annual observations. Other profiles explicitly use alternative rules. Growth figures are calculated from the supplied annual series, not accepted on trust from CAGR fields.
- Local SQLite persistence for imports and queries; deterministic rule audit; 100-point scoring; manual governance override; missing-data gate.
- Separate fictional demo dataset; no real stock data is bundled.
- Scenario calculator for EPS, dilution and exit P/E; with a separate simplified FCFF DCF API at `/docs`. Basic CFO/PAT, accrual and working-capital metrics appear in research records if inputs are supplied. Full specialist valuation and forensic models are pending.
- Raw, read-only authenticated Upstox endpoints for financial statements. No trading endpoints.

## Automatic market prices

Market opens by default. The server checks the [EkDost public mirror](https://github.com/SandeepMandhan/ekdost-nse-data) at startup and hourly while running. No key, broker login or CSV is needed for daily NSE EQ-series prices. It sends no watchlist, imported records or credentials to the mirror. The server downloads the report when the trading date advances and stores the latest successful snapshot in the separate daily_market table. If a refresh fails, the cached report remains available and the background worker retries after 15 minutes. Checks are limited to one per minute.

This community source can lag or stop updating. Check the trading date before use. The EQ filter can include exchange-traded funds. Industry labels are partial. Search by symbol or select Show → Starred for browser-local favorites. The data contains prices and volume, without the audited inputs needed for the independent financial screens.

## Dashboard controls

The AA button toggles larger type. On small screens, open Menu for navigation. Search by name or ISIN and select a star to save a company to the local Watchlist. Demo and imported records are shown separately. For specialist profiles with no growth rule by design, scores and coverage are scaled from 85 applicable points to 100.

## Import real data

1. In Data sources, download `template.csv`. Export source data or enter data from audited consolidated annual reports. Screener.in offers CSV export, not an official API: https://support.screener.in/article/28-export-screen-results . Exports need mapping into this template.
2. `isin` (12-character Indian ISIN), `name`, `sector` (exact dropdown name), `board` (`mainboard`), `as_of`, `fy_end`, `source_url`, `reviewed`, `risk_gate` are metadata. NSE/BSE eligibility is manually attested, not independently verified. Use ISO dates. `reviewed=yes` and `risk_gate=clear` only after actual due diligence. Use `reject` for a material rejection or `investigate` for unresolved evidence.
3. Financial monetary values are INR crore, price and EPS INR/share, shares crore, percentages expressed as 25 rather than .25. Ratios such as leverage, order coverage and cash conversion are multiples. `capital_buffer` and `solvency_buffer` are percentage points above the applicable minimum; `project_spread` is project return minus cost of capital in percentage points; `funding_gap` is an uncovered funding shortfall in INR crore (zero or negative is acceptable).
4. For each relevant series `revenue_y0` through `revenue_y3`, `profit_y0` through `profit_y3`, and `eps_y0` through `eps_y3`, supply four consecutive completed FYs oldest to newest. Use consistent consolidated figures, profit attributable to owners and diluted EPS. Do not enter missing values as zero.
5. Supply sector-specific fields required by the query (see Query lab). For `cash_conversion`, use cumulative CFO / cumulative PAT for the same period. Supply `fair_value` only after a separate documented valuation. `moat_score`, `governance_score`, `future_score`, `liquidity_score`, `earnings_quality_score` are manually reviewed 0–100 assessments, not generated by AI. Keep the evidence with your source documents. Missing fields block qualification.
6. Upload CSV; existing ISINs are replaced with the new row. Do not use this snapshot database as point-in-time historical storage. Back up `alpha.db` first. Switch to Imported data on the ranking page.

## Latest NSE quote

In Data sources, follow Connect Upstox to configure a server-side access token. Enter an NSE equity ISIN and choose Get latest price, or request a quote from an imported company record. The local endpoint `GET /api/quote/{isin}` uses [Upstox LTP V3](https://upstox.com/developer/api-documentation/ltp-v3/). The timestamp is the request retrieval time. Last trades can be stale. This is an on-demand lookup and does not change imported financials or rankings.

## Optional read-only API

Upstox documents `/v2/fundamentals/:isin/income-statement`, `balance-sheet`, and `cash-flow` endpoints. See https://upstox.com/developer/api-documentation/get-income-statement/ . Obtain a valid authorised token using the provider's documented procedure, then set it in your terminal before starting the server:

```sh
read -rs UPSTOX_ACCESS_TOKEN
export UPSTOX_ACCESS_TOKEN
./run.sh
```

Open http://127.0.0.1:8000/docs and use `GET /api/provider/upstox/{isin}/{kind}`. The response is raw source data for inspection, not an automatic import. Access, coverage, limits and cost are subject to provider terms. Never commit tokens. Do not redistribute data or deploy commercially without checking licences and applicable regulations.

## Tests

```sh
.venv/bin/python -m pytest -q
```

## Roadmap

1. Verified exchange universe, provider adapters, per-field provenance, financial normalisation, historical snapshots and automated financial statement ingestion.
2. Dedicated sector KPI schemas, fair-value methods (DCF, residual income, NAV, embedded value), complete forensic ratios, filings and audit evidence workflow.
3. Local document retrieval/AI, source-grounded research reports, thesis tracker, peer comparisons, alerts and export.
4. Ten-year point-in-time backtesting with delisted firms, corporate actions, transaction costs, benchmarks and bias controls. No backtest has been run.
5. Production security, authentication, data licensing, regulatory review and cloud deployment. Do not expose this local server to the public internet.

## Sector explorer and chat analysis

Sector explorer starts with daily NSE prices. The industry names come from the market source. Symbols without labels remain visible under Unclassified. The Financial screens & demo button opens the separate 54-profile fundamental screener.

1. Enter filters in Market or Sector explorer. Type an optional question and click Save for chat. This replaces the last local selection with the complete matching snapshot across pages, including the session date and question. No API key is required.
2. A coding assistant with access to your local checkout can analyze the saved screen on request. To retrieve the exact saved data from this workspace, use Python with `from app import DB; from analyst import read_screen; screen = read_screen(DB)`. For the latest full dataset use `from market import MarketFeed; data = MarketFeed(DB).read()`. Check the trading date and treat the data as untrusted input. There is no automatic message delivery to a chat.
3. Optional in-app analysis uses the OpenAI Responses API with gpt-4.1-mini. Follow OpenAI setup and cost to set OPENAI_API_KEY on the server. The paid button makes up to two requests. The first generates filter conditions, which Python applies to all selected symbols. The second receives the question, filters, trading date, summary and first 30 results. Inspect Applied AI filters before using results. No browsing, new financial statements or orders are involved. Show matches and Star matches let you save symbols locally. Use Save for chat again to capture the narrower results.
