import asyncio
import argparse
from src.agents.controller import create_workflow
from src.db.database import init_db

async def run_agent(query: str, limit: int, location: str):
    """Initializes and runs the LangGraph agent workflow."""
    print(f"Starting OLX Agent for query: '{query}' in '{location}' (Limit: {limit})")
    
    # Initialize DB
    init_db()
    
    # Create Graph
    graph = create_workflow()
    
    # Initial State
    initial_state = {
        "query": query,
        "limit": limit,
        "location_slug": location,
        "listings": [],
        "analyzed_data": [],
        "ranked_results": []
    }
    
    # Run
    try:
        final_state = await graph.ainvoke(initial_state)
        print("\n" + "="*50)
        print("AGENT EXECUTION COMPLETE")
        print(f"Total listings processed: {len(final_state['ranked_results'])}")
        print("Check the 'output/ranked_iphones.xlsx' file for results.")
        print("="*50)
    except Exception as e:
        print(f"An error occurred during execution: {e}")

def main():
    parser = argparse.ArgumentParser(description="OLX iPhone Buyer Agent - Find the best deals.")
    parser.add_argument("--query", type=str, default="iphone", help="Search query for OLX (default: iphone)")
    parser.add_argument("--limit", type=int, default=5, help="Number of listings to process (default: 5)")
    parser.add_argument("--location", type=str, default="indirapuram_g4058947", help="OLX location slug (default: Indirapuram)")
    
    args = parser.parse_args()
    
    asyncio.run(run_agent(args.query, args.limit, args.location))

if __name__ == "__main__":
    main()
