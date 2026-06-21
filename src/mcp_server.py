import asyncio
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

# Ensure the project root is on sys.path so src.* imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from src.agents.extractor import extract_iphone_details
from src.agents.ranker import calculate_score, rank_listings, MARKET_PRICES
from src.schemas.listing import OLXListing
from src.scrapers.olx_scraper import OLXScraper

mcp = FastMCP("olx-iphone-agent")

KNOWN_LOCATIONS = {
    "Indirapuram (Ghaziabad)": "indirapuram_g5340639",
    "Vaishali (Ghaziabad)": "vaishali_g5340750",
    "Noida": "noida_g4059326",
    "Delhi": "delhi_g4058659",
}


def _serialize_ranked(ranked) -> list:
    return [
        {
            "rank": item.rank,
            "title": item.listing.title,
            "price_inr": item.listing.price,
            "location": item.listing.location,
            "model": item.analysis.model,
            "storage": item.analysis.storage,
            "battery_health": item.analysis.battery_health,
            "has_box": item.analysis.has_box,
            "has_charger": item.analysis.has_charger,
            "has_bill": item.analysis.has_bill,
            "repair_history": item.analysis.repair_history,
            "overall_score": item.overall_score,
            "ready_to_buy": item.relevant_to_buy,
            "recommendation": item.recommendation_reason,
            "questions_for_seller": item.analysis.questions_for_seller,
            "url": item.listing.url,
        }
        for item in ranked
    ]


@mcp.tool()
async def search_iphones(
    query: str,
    location_slug: str = "indirapuram_g5340639",
    limit: int = 5,
) -> str:
    """
    Search and rank used iPhone listings from OLX India.

    Scrapes listings, runs Gemini analysis on each description (handles Hinglish),
    and scores them by price vs market value, battery health, accessories, and repair history.

    Args:
        query: Search term e.g. 'iphone 13', 'iphone 14 pro max'
        location_slug: OLX location slug. Use get_locations() to see options.
        limit: Max listings to fetch and analyze (1-10, default 5).
    """
    scraper = OLXScraper(search_query=query, location_slug=location_slug)
    listings = await scraper.fetch_listings(limit=min(limit, 10))

    if not listings:
        return "No listings found. Try a different query or location slug."

    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as pool:
        analyses = await asyncio.gather(
            *[loop.run_in_executor(pool, extract_iphone_details, listing) for listing in listings]
        )

    ranked = rank_listings(list(zip(listings, analyses)))
    return json.dumps(_serialize_ranked(ranked), indent=2, ensure_ascii=False)


@mcp.tool()
def get_locations() -> str:
    """
    Return all supported OLX India location slugs.
    Pass the slug value to search_iphones() as location_slug.
    """
    return json.dumps(
        [{"name": name, "slug": slug} for name, slug in KNOWN_LOCATIONS.items()],
        indent=2,
    )


@mcp.tool()
def get_market_price(model: str) -> str:
    """
    Return the reference second-hand market price in INR for a given iPhone model.
    Useful for judging whether a listing is a good deal before calling search_iphones.

    Args:
        model: iPhone model name e.g. 'iPhone 13', 'iPhone 15 Pro Max'
    """
    for known_model, price in MARKET_PRICES.items():
        if known_model.lower() in model.lower() or model.lower() in known_model.lower():
            return f"{known_model}: ₹{price:,} (reference market price, used condition)"

    available = ", ".join(MARKET_PRICES.keys())
    return f"Model not in reference table. Available: {available}"


@mcp.tool()
async def analyze_listing_url(url: str) -> str:
    """
    Scrape and analyze a single OLX listing URL for a used iPhone.
    Returns a detailed score and seller questions without needing a search query.

    Args:
        url: Full OLX listing URL e.g. https://www.olx.in/item/iphone-13-ID...
    """
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
    from crawl4ai.extraction_strategy import JsonCssExtractionStrategy

    schema = {
        "name": "OLX Single Listing",
        "baseSelector": "body",
        "fields": [
            {"name": "title", "selector": "h1", "type": "text"},
            {"name": "price", "selector": '[data-aut-id="item-price"], [data-aut-id="itemPrice"]', "type": "text"},
            {"name": "description", "selector": '[data-aut-id="itemDescriptionContent"]', "type": "text"},
            {"name": "location", "selector": '[data-aut-id="item-location"]', "type": "text"},
        ],
    }

    cfg = CrawlerRunConfig(
        extraction_strategy=JsonCssExtractionStrategy(schema, verbose=False),
        magic=True,
        simulate_user=True,
    )

    async with AsyncWebCrawler(config=BrowserConfig(headless=True)) as crawler:
        result = await crawler.arun(url=url, config=cfg)

    data = json.loads(result.extracted_content or "[{}]")
    d = data[0] if data else {}

    try:
        price = float(str(d.get("price", "0")).replace("₹", "").replace(",", "").strip())
    except (ValueError, AttributeError):
        price = 0.0

    listing = OLXListing(
        title=str(d.get("title", "Unknown")).strip(),
        price=price,
        description=str(d.get("description", "Description not found")).strip(),
        location=str(d.get("location", "Unknown")).strip(),
        url=url,
        images=[],
    )

    loop = asyncio.get_event_loop()
    analysis = await loop.run_in_executor(None, extract_iphone_details, listing)
    score = calculate_score(listing, analysis)

    return json.dumps(
        {
            "title": listing.title,
            "price_inr": listing.price,
            "location": listing.location,
            "model": analysis.model,
            "storage": analysis.storage,
            "battery_health": analysis.battery_health,
            "has_box": analysis.has_box,
            "has_charger": analysis.has_charger,
            "has_bill": analysis.has_bill,
            "repair_history": analysis.repair_history,
            "condition_score": analysis.condition_score,
            "overall_score": score,
            "ready_to_buy": score >= 60 and len(analysis.questions_for_seller) == 0,
            "questions_for_seller": analysis.questions_for_seller,
            "url": url,
        },
        indent=2,
        ensure_ascii=False,
    )


if __name__ == "__main__":
    mcp.run()
