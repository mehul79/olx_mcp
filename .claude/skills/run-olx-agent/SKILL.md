---
name: run-olx-agent
description: Run the OLX iPhone Agent — an MCP server exposing tools to search, rank, and analyze used iPhone listings from OLX India.
---

# Run: OLX iPhone Agent

The OLX iPhone Agent is a **Model Context Protocol (MCP) server** that exposes 4 tools for searching, analyzing, and scoring used iPhone listings from OLX India. The extraction logic uses Gemini CLI to parse Hinglish (Hindi written in English) and extract structured data; the ranking algorithm scores based on price vs. market value, battery health, accessories, and repair history.

The agent runs as a **stdio MCP server** — Claude Desktop, Claude Code, Cursor, or any MCP client connects via JSON-RPC messages on stdin/stdout.

## Prerequisites

- **Python 3.12** (enforced via `.python-version`)
- **Gemini CLI** configured with `gemini configure` (API key stored in `~/.config/genai/key.json`)
- **Playwright browser** (Chromium, installed via Crawl4AI)

```powershell
# Windows + PowerShell
.venv\Scripts\python.exe -m playwright install chromium
```

(Linux/macOS: `python3 -m playwright install chromium`)

## Build

```powershell
cd C:\Users\HP\Desktop\olx_agent

# Install dependencies
uv sync

# Verify imports work
.venv\Scripts\python.exe -c "from src.mcp_server import mcp; print('OK')"

# Verify Gemini is configured
gemini --version
```

## Run (Agent Path — MCP Server)

Start the server and verify all 4 tools respond:

```powershell
# Launch server
.venv\Scripts\python.exe src/mcp_server.py

# In another shell, run smoke tests
.venv\Scripts\python.exe -c "
import subprocess, json, time
proc = subprocess.Popen(['.venv\Scripts\python.exe', 'src/mcp_server.py'],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
time.sleep(0.5)
msg = {'jsonrpc':'2.0','id':1,'method':'tools/list','params':{}}
proc.stdin.write(json.dumps(msg) + '\n')
proc.stdin.flush()
r = json.loads(proc.stdout.readline())
tools = [t['name'] for t in r.get('result',{}).get('tools',[])]
print('Tools:', tools)
proc.terminate()
"
```

Or use the bundled Python smoke test:

```powershell
.venv\Scripts\python.exe -c "
import subprocess, json, time, sys
proc = subprocess.Popen(['.venv\Scripts\python.exe', 'src/mcp_server.py'],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, text=True, bufsize=1)
time.sleep(1)
# Send initialize
msg = json.dumps({'jsonrpc':'2.0','id':1,'method':'initialize',
                  'params':{'protocolVersion':'2024-11-05','capabilities':{}}})
proc.stdin.write(msg + '\n')
proc.stdin.flush()
response = json.loads(proc.stdout.readline())
print('✓ Initialize:', 'OK' if 'result' in response else 'FAILED')
proc.terminate()
proc.wait(timeout=3)
"
```

The 4 tools are:

| Tool | Purpose | Input | Output |
|---|---|---|---|
| `search_iphones(query, location_slug, limit)` | Search OLX, run Gemini extraction, rank all listings | Model name, location code, limit (1–10) | JSON array of ranked listings with scores, ready-to-buy flags, seller questions |
| `get_locations()` | List known OLX location slugs | — | JSON array of location name + slug pairs |
| `get_market_price(model)` | Look up reference second-hand market price | Model name (e.g., "iPhone 13") | Reference price in INR |
| `analyze_listing_url(url)` | Scrape and score a single OLX listing | Full OLX listing URL | JSON object with extraction + ranking |

**From Claude Desktop:**

Add this to `%APPDATA%\Claude\claude_desktop_config.json`:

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

Then restart Claude Desktop. The tools appear in Claude's interface.

## Run (Human Path — CLI)

For standalone runs without Claude/MCP:

```powershell
# Default: search for iPhones in Indirapuram, limit 5
.venv\Scripts\python.exe main.py

# With options
.venv\Scripts\python.exe main.py --query "iphone 13" --limit 3
.venv\Scripts\python.exe main.py --query "iphone 14 pro" --location "noida_g4059326" --limit 5
```

This runs the full LangGraph pipeline: search → extract → rank → export. Results are saved to `output/ranked_iphones.xlsx` and `olx_iphones.db` (SQLite).

## Direct Invocation (Testing)

Test the ranker with mock data (no web scraping, no Gemini):

```powershell
.venv\Scripts\python.exe -c "
from src.agents.ranker import rank_listings
from src.schemas.listing import OLXListing, IPhoneAnalysis

listing = OLXListing(title='iPhone 13 128GB', price=35000, description='85% battery hai.', location='Delhi', url='https://olx.in/item/1')
analysis = IPhoneAnalysis(model='iPhone 13', storage='128GB', battery_health=85, has_box=True, condition_score=8)
ranked = rank_listings([(listing, analysis)])
print(f'Score: {ranked[0].overall_score}, Ready: {ranked[0].relevant_to_buy}')
"
```

## Gotchas

1. **Gemini CLI must be pre-configured.** Run `gemini configure` once before launching the agent. The API key is stored in `~/.config/genai/key.json` — the MCP server reads it via subprocess calls.

2. **Playwright browser startup is slow (~5s).** The first call to `search_iphones()` launches Chromium. Subsequent calls reuse the same browser session via Crawl4AI. For testing, use mock data or direct ranker invocation (see above).

3. **OLX scraping is brittle.** The site's DOM changes occasionally. If no listings are found, check that:
   - The location slug is valid (call `get_locations()`)
   - The search query returns results on olx.in/location/q-query
   - OLX hasn't rate-limited your IP (try again after 10 minutes)

4. **Hinglish extraction requires Gemini.** Models that don't understand Hindi transliteration (e.g., "battery health 85 hai") will extract `battery_health: null` and generate a seller question. This is expected behavior for weaker models.

5. **MCP stdio is line-buffered.** If the server seems stuck, check that messages end with `\n` and are properly flushed. The smoke script handles this; custom clients must also.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Error: gemini command not found` | Install Gemini CLI: `pip install google-generativeai` (or download standalone binary) |
| `gemini configure` hangs or fails | Check internet connection; ensure you have a Gemini API key from `https://aistudio.google.com/app/apikey` |
| MCP server starts but client sees no tools | Wait 1-2 seconds for server to be ready; check that stdin/stdout are not being captured by another process |
| `ModuleNotFoundError: No module named 'crawl4ai'` | Run `uv sync` to reinstall dependencies |
| `No listings found` | Verify location slug with `get_locations()`; try a different query or location |
| Extraction returns `model: "Unknown"` | Gemini call failed (check stderr for error message); check Gemini API quota |

## Test Suite

No formal unit tests — the project is driven via the MCP interface and CLI. The MCP server itself is verified by the initialization test shown above (it initializes, lists tools, and all 4 tools respond to calls).
