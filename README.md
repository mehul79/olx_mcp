# OLX iPhone Agent

An AI-powered agent that scrapes, analyzes, and ranks iPhone listings from OLX India using Playwright, LangGraph, and Gemini.

## Features
- **Smart Scraping:** Bypasses basic bot detection to extract raw listing data and exact locations.
- **Hinglish Understanding:** Uses Gemini LLM to interpret complex "Hinglish" descriptions.
- **Intelligent Prioritization:** Automatically figures out what information is missing and prioritizes critical questions (Battery Health > Box/Charger > Repair History).
- **Local Database:** Saves all scraped listings and LLM analysis to a local SQLite database (`olx_iphones.db`).
- **Excel Export:** Generates a clean Excel spreadsheet (`output/ranked_iphones.xlsx`) indicating if a phone is "Ready to Buy" and what "Pending Questions" to ask.

## Setup
1. Ensure Python 3.12+ and `uv` are installed.
2. Install dependencies:
   ```bash
   uv sync
   ```
3. Install Playwright browsers:
   ```bash
   .venv\Scripts\python.exe -m playwright install chromium
   ```
4. Ensure Gemini CLI is configured (`gemini configure`).

## Usage
Run the agent using the `main.py` entry point:

```bash
.venv\Scripts\python.exe main.py --query "iphone 13" --limit 5
```

### Location Filtering
The agent defaults to searching in **Indirapuram, Ghaziabad**. You can change the location using the `--location` flag.

**Verified Location Codes:**
*   **Indirapuram:** `indirapuram_g5340639` *(Default)*
*   **Vaishali:** `vaishali_g5340750`
*   **Noida:** `noida_g4059326`
*   **Delhi:** `delhi_g4058659`

**Example:**
```bash
.venv\Scripts\python.exe main.py --query "iphone 14 pro" --location "noida_g4059326" --limit 3
```
