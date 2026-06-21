import asyncio
import pandas as pd
import os
from typing import TypedDict, List, Annotated
from langgraph.graph import StateGraph, END
from src.scrapers.olx_scraper import OLXScraper, OLXListing
from src.agents.extractor import extract_iphone_details
from src.agents.ranker import rank_listings
from src.schemas.listing import RankedListing
from src.db.database import init_db, save_ranked_listing

class AgentState(TypedDict):
    query: str
    limit: int
    location_slug: str
    listings: List[OLXListing]
    analyzed_data: List[tuple] # List of (Listing, Analysis)
    ranked_results: List[RankedListing]

async def search_node(state: AgentState):
    """Fetches listings from OLX."""
    print(f"--- Searching for: {state['query']} in {state.get('location_slug', 'All India')} ---")
    scraper = OLXScraper(
        search_query=state['query'], 
        location_slug=state.get('location_slug')
    )
    listings = await scraper.fetch_listings(limit=state.get('limit', 5))
    return {"listings": listings}

async def extraction_node(state: AgentState):
    """Analyzes each listing using Gemini CLI."""
    print(f"--- Extracting details for {len(state['listings'])} listings ---")
    analyzed_data = []
    for listing in state['listings']:
        analysis = extract_iphone_details(listing)
        analyzed_data.append((listing, analysis))
    return {"analyzed_data": analyzed_data}

async def ranking_node(state: AgentState):
    """Ranks and scores the analyzed listings."""
    print("--- Ranking deals ---")
    ranked_results = rank_listings(state['analyzed_data'])
    
    # Persist to DB
    print("--- Saving results to Database ---")
    for res in ranked_results:
        save_ranked_listing(res)
        
    return {"ranked_results": ranked_results}

async def export_node(state: AgentState):
    """Exports the ranked results to an Excel file."""
    print("--- Exporting results to Excel ---")
    output_dir = "output"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    filepath = os.path.join(output_dir, "ranked_iphones.xlsx")
    
    data = []
    for res in state['ranked_results']:
        data.append({
            "Rank": res.rank,
            "Model": res.analysis.model,
            "Price": res.listing.price,
            "Location": res.listing.location,
            "Battery %": res.analysis.battery_health or "Missing",
            "Condition (1-10)": res.analysis.condition_score,
            "Score": res.overall_score,
            "Ready to Buy": "✅ YES" if res.relevant_to_buy else "❌ NO",
            "Questions to Ask Seller": " | ".join(res.analysis.questions_for_seller) if res.analysis.questions_for_seller else "None",
            "Recommendation Reason": res.recommendation_reason,
            "Raw Description": res.listing.description,
            "OLX URL": res.listing.url
        })
    
    df = pd.DataFrame(data)
    df.to_excel(filepath, index=False)
            
    print(f"--- Results exported to {filepath} ---")
    return state

def create_workflow():
    workflow = StateGraph(AgentState)
    
    # Add Nodes
    workflow.add_node("search", search_node)
    workflow.add_node("extract", extraction_node)
    workflow.add_node("rank", ranking_node)
    workflow.add_node("export", export_node)
    
    # Define Edges
    workflow.set_entry_point("search")
    workflow.add_edge("search", "extract")
    workflow.add_edge("extract", "rank")
    workflow.add_edge("rank", "export")
    workflow.add_edge("export", END)
    
    return workflow.compile()

if __name__ == "__main__":
    # Test run
    init_db()
    graph = create_workflow()
    initial_state = {
        "query": "iphone 13", 
        "limit": 2, 
        "listings": [], 
        "analyzed_data": [], 
        "ranked_results": []
    }
    
    async def run():
        final_state = await graph.ainvoke(initial_state)
        print("\n--- Process Complete ---")

    asyncio.run(run())
