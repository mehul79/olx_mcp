# Replace Gemini CLI with OSS Model for Extraction

## Context
The current `extractor.py` calls Gemini via a CLI subprocess, writing a temp file to avoid shell escaping. It's slow (CLI startup overhead per listing), brittle (temp file management, markdown stripping), and requires Gemini configured as a system tool. The goal is to replace it with a small local OSS model via Ollama — simpler code, faster, free, no API key, and works natively async.

---

## No Fine-Tuning Needed

The extraction task is: short text (~200-400 tokens) → fixed 11-field JSON schema. This is a solved problem for modern small models. What you need instead:

- **Ollama's `format='json'`** — forces guaranteed valid JSON output (no markdown stripping needed)
- **2–3 Hinglish few-shot examples** in the system prompt to calibrate the model

---

## Recommended Models (via Ollama, local)

| Model | Size | Speed | Quality | Best for |
|---|---|---|---|---|
| **llama3.2:3b** | 2 GB | Very fast | Good | Start here — handles simple extraction well |
| **phi3.5:mini** | 2.4 GB | Very fast | Very good | Best small model for structured extraction |
| **llama3.1:8b** | 4.7 GB | Fast | Excellent | Step up if 3B misses Hinglish edge cases |
| **qwen2.5:7b** | 4.7 GB | Fast | Excellent | Strongest multilingual (best Hinglish) |

**Recommendation: start with `llama3.2:3b`.** It's 2GB, very fast, and the extraction task (short input + fixed schema + forced JSON) is simple enough that a 3B model handles it comfortably. Upgrade to `llama3.1:8b` only if you see quality issues with Hinglish.

---

## Changes

### 1. Add `ollama` to `pyproject.toml`
```
"ollama>=0.4.0"
```

### 2. Rewrite `src/agents/extractor.py`
Replace the entire subprocess/temp-file approach with the `ollama` Python library.

**Key improvements:**
- `format='json'` on the API call forces valid JSON — eliminates all the markdown cleanup logic
- No temp files, no subprocess
- System prompt + 2 Hinglish few-shot examples in the prompt
- Cleaner error handling — same fallback `IPhoneAnalysis` on failure
- Function signature stays identical: `extract_iphone_details(listing: OLXListing) -> IPhoneAnalysis`

**New structure:**
```python
import ollama, json
from src.schemas.listing import OLXListing, IPhoneAnalysis

MODEL = "llama3.2:3b"  # swap to llama3.1:8b or qwen2.5:7b for better quality

SYSTEM_PROMPT = """You extract structured iPhone listing data from OLX India ads.
Output ONLY valid JSON matching the schema. Handle Hinglish (Hindi in English script).

Examples:
Input: "battery health 85 hai, box ke saath, screen nahi change hua"
Means: battery_health=85, has_box=true, repair_history=null (no repairs)

Input: "display change karaya tha, charger nahi hai"
Means: repair_history="display replaced", has_charger=false
"""

def extract_iphone_details(listing: OLXListing) -> IPhoneAnalysis:
    prompt = f"""Title: {listing.title}
Price: {listing.price}
Description: {listing.description}

Extract into JSON with fields: model, storage, battery_health (int or null),
repair_history (str or null), usage_duration, has_box, has_charger, has_bill,
damage_indicators (list), condition_score (1-10), questions_for_seller (list).

Questions priority — only add if not answered:
1. "What is the battery health?" (if missing)
2. "Do you have the original box and charger?" (if not mentioned)
3. "Has the battery or display ever been replaced or repaired?" (if unknown)"""

    try:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            format="json",
        )
        data = json.loads(response["message"]["content"])
        return IPhoneAnalysis(**data)
    except Exception as e:
        print(f"Extraction error: {e}")
        return IPhoneAnalysis(
            model="Unknown",
            condition_score=1,
            questions_for_seller=["Could not parse listing. Manual check required."]
        )
```

Nothing else changes — `controller.py`, `mcp_server.py`, `ranker.py` all call `extract_iphone_details()` with the same signature.

---

## Setup Required (one-time)

```bash
# Install Ollama: https://ollama.com/download
ollama pull llama3.2:3b   # 2GB download

# Install Python binding
uv sync
```

---

## Verification
1. `uv sync` — resolves cleanly with `ollama` added
2. `ollama list` — confirm model is pulled
3. `.venv\Scripts\python.exe -c "from src.agents.extractor import extract_iphone_details; print('OK')`
4. Quick smoke test — run `main.py` with `--limit 1` and confirm a ranked result comes back with extracted fields
5. Check MCP server still loads: `from src.mcp_server import mcp`
