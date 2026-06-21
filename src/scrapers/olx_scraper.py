import json
from typing import List
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
from crawl4ai.extraction_strategy import JsonCssExtractionStrategy
from src.schemas.listing import OLXListing

SEARCH_SCHEMA = {
    "name": "OLX Search Results",
    "baseSelector": 'li[data-aut-id^="itemBox"]',
    "fields": [
        {"name": "title", "selector": '[data-aut-id="itemTitle"]', "type": "text"},
        {"name": "price", "selector": '[data-aut-id="itemPrice"]', "type": "text"},
        {"name": "location", "selector": '[data-aut-id="itemDetailsAddress"]', "type": "text"},
        {"name": "url", "selector": "a", "type": "attribute", "attribute": "href"},
    ],
}

DETAIL_SCHEMA = {
    "name": "OLX Listing Detail",
    "baseSelector": "body",
    "fields": [
        {"name": "description", "selector": '[data-aut-id="itemDescriptionContent"]', "type": "text"},
        {"name": "location", "selector": '[data-aut-id="item-location"], [data-aut-id="itemLocationEliteSeller"]', "type": "text"},
    ],
}


class OLXScraper:
    def __init__(self, search_query: str = "iphone", location_slug: str = "indirapuram_g5340639"):
        self.search_query = search_query
        if location_slug:
            self.base_url = f"https://www.olx.in/{location_slug}/q-{search_query.replace(' ', '-')}"
        else:
            self.base_url = f"https://www.olx.in/items/q-{search_query.replace(' ', '-')}"

    async def fetch_listings(self, limit: int = 10) -> List[OLXListing]:
        browser_cfg = BrowserConfig(headless=True)

        search_cfg = CrawlerRunConfig(
            extraction_strategy=JsonCssExtractionStrategy(SEARCH_SCHEMA, verbose=False),
            js_code="window.scrollTo(0, document.body.scrollHeight / 2);",
            wait_for="() => document.querySelectorAll('li[data-aut-id]').length > 0",
            magic=True,
            simulate_user=True,
        )

        detail_cfg = CrawlerRunConfig(
            extraction_strategy=JsonCssExtractionStrategy(DETAIL_SCHEMA, verbose=False),
            magic=True,
            simulate_user=True,
        )

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            print(f"Navigating to: {self.base_url}")
            search_result = await crawler.arun(url=self.base_url, config=search_cfg)

            raw_items = []
            try:
                raw_items = json.loads(search_result.extracted_content or "[]")
            except (json.JSONDecodeError, TypeError):
                pass

            preliminary = []
            for item in raw_items[:limit]:
                href = item.get("url", "")
                if not href or "/item/" not in href:
                    continue
                url = f"https://www.olx.in{href}" if href.startswith("/") else href
                try:
                    price = float(
                        str(item.get("price", "0"))
                        .replace("₹", "").replace(",", "").strip()
                    )
                except (ValueError, AttributeError):
                    price = 0.0
                preliminary.append({
                    "title": str(item.get("title", "Unknown")).strip(),
                    "price": price,
                    "location": str(item.get("location", "Unknown")).strip(),
                    "url": url,
                })

            if not preliminary:
                print(f"No listings found at: {self.base_url}")
                return []

            print(f"Found {len(preliminary)} listings. Fetching details in parallel...")

            detail_results = await crawler.arun_many(
                urls=[p["url"] for p in preliminary],
                config=detail_cfg,
            )

            listings = []
            for item_info, detail in zip(preliminary, detail_results):
                description = "Description not found"
                location = item_info["location"]
                try:
                    detail_data = json.loads(detail.extracted_content or "[{}]")
                    d = detail_data[0] if detail_data else {}
                    description = d.get("description", "").strip() or "Description not found"
                    location = d.get("location", "").strip() or location
                except (json.JSONDecodeError, TypeError, IndexError):
                    pass

                listings.append(OLXListing(
                    title=item_info["title"],
                    price=item_info["price"],
                    description=description,
                    location=location,
                    url=item_info["url"],
                    images=[],
                ))

            return listings
