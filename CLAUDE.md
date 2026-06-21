# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

OLX iPhone Agent is an AI-powered autonomous agent that scrapes used iPhone listings from OLX India, analyzes them via Gemini LLM (including Hinglish text), scores them against market prices, and outputs a ranked Excel spreadsheet.

## Commands

This project uses `uv` as the package manager. All commands run inside the virtualenv at `.venv/`.

```bash
# Install dependencies
uv sync

# Install Playwright browser (one-time — crawl4ai uses Playwright under the hood)
.venv\Scripts\python.exe -m playwright install chromium

# Run the CLI agent (default: Indirapuram, limit=5)
.venv\Scripts\python.exe main.py
.venv\Scripts\python.exe main.py --query "iphone 13" --limit 5
.venv\Scripts\python.exe main.py --query "iphone 14 pro" --location "noida_g4059326" --limit 3

# Run the MCP server (stdio transport — used by Claude Desktop / Claude Code)
.venv\Scripts\python.exe src/mcp_server.py

# Run tests
.venv\Scripts\python.exe test_logic.py          # Extraction & ranking with Hinglish samples
.venv\Scripts\python.exe test_ncr_locations.py  # Validates OLX location slugs

# Debug scraper (saves raw HTML for inspection)
.venv\Scripts\python.exe debug_scraper.py
```

**pytest** is available for any new tests: `.venv\Scripts\python.exe -m pytest`

**Gemini must be configured before running:** `gemini configure`

### Connecting the MCP server to Claude Desktop

Add this block to `%APPDATA%\Claude\claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "olx-iphone-agent": {
      "command": "C:\\Users\\HP\\Desktop\\olx_agent\\.venv\\Scripts\\python.exe",
      "args": ["C:\\Users\\HP\\Desktop\\olx_agent\\src\\mcp_server.py"]
    }
  }
}
```

## Architecture

The pipeline is a **linear LangGraph workflow** with 5 nodes (defined in `src/agents/controller.py`):

```
search → extract → rank → export → END
```

1. **search** — `OLXScraper` in `src/scrapers/olx_scraper.py` uses Crawl4AI (`magic=True`, `simulate_user=True`) for bot-resistant crawling. Two-pass: collects URLs from the search results page via `JsonCssExtractionStrategy`, then fetches all detail pages **in parallel** with `arun_many()`. Falls back to `MockOLXScraper` (3 hard-coded listings) for development without a live browser.

2. **extract** — `src/agents/extractor.py` calls the Gemini CLI for each listing. Passes the prompt via a temp file (not shell args) to avoid escaping issues. The prompt explicitly handles **Hinglish** (Hindi mixed with English, e.g., "battery health 85 hai"). Returns structured `IPhoneAnalysis`.

3. **rank** — `src/agents/ranker.py` scores each listing 0–100 (base 50) using:
   - Price vs. market reference table (±30 pts)
   - Battery health (±10 pts)
   - Accessories completeness: box/bill/charger (±15 pts)
   - Repair history (−20 pts for screen/battery replacement)
   - Condition score from Gemini (±10 pts)
   - Marks "Ready to Buy" only if score ≥ 60 AND no pending seller questions

4. **export** — Writes `output/ranked_iphones.xlsx` and saves to `olx_iphones.db` (SQLite, two tables: `listings` and `analysis`).

## MCP Server (`src/mcp_server.py`)

Built with `FastMCP` (from the `mcp` package). Exposes 4 tools over stdio transport:

| Tool | What it does |
|---|---|
| `search_iphones(query, location_slug, limit)` | Full pipeline — scrape → Gemini extract → rank. Returns JSON array of ranked listings. |
| `get_locations()` | Lists known OLX location slugs (Indirapuram, Vaishali, Noida, Delhi). |
| `get_market_price(model)` | Looks up the reference market price for a model from `MARKET_PRICES` in `ranker.py`. |
| `analyze_listing_url(url)` | Scrapes and scores a single OLX listing URL directly. |

The Gemini CLI calls inside `extract_iphone_details` are synchronous (subprocess), so they're dispatched with `loop.run_in_executor(ThreadPoolExecutor)` to avoid blocking the async server loop.

## Data Models (`src/schemas/listing.py`)

Three Pydantic models flow through the pipeline:
- `OLXListing` — raw scraped data
- `IPhoneAnalysis` — Gemini extraction output (model, storage, battery %, repair history, seller questions)
- `RankedListing` — final output (listing + analysis + score + buy flag + recommendation reason)

## LangGraph State

`AgentState` in `controller.py` carries: `query`, `limit`, `location_slug`, `listings`, `analyzed_data`, `ranked_results`.

## Key Implementation Notes

- **OLX location slugs** follow the format `cityname_gNNNNNNN` (e.g., `indirapuram_g5340639`). Valid NCR slugs are tested in `test_ncr_locations.py`.
- **Bot detection**: Playwright stealth + custom user-agent + 2-second delays between requests.
- **Gemini output**: JSON wrapped in markdown fences — `extractor.py` strips the fences before parsing.
- **Database**: SQLite for MVP; schema is designed to migrate to PostgreSQL+pgvector for semantic search later.
- **Output directory** (`output/`) is created at runtime if missing.

## Python Version

Python 3.12 (enforced via `.python-version`).
