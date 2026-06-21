from typing import List
from src.schemas.listing import OLXListing, IPhoneAnalysis, RankedListing

# Simple market price reference (example values in INR)
MARKET_PRICES = {
    "iPhone 15 Pro Max": 120000,
    "iPhone 15 Pro": 100000,
    "iPhone 15": 70000,
    "iPhone 14": 55000,
    "iPhone 13": 45000,
    "iPhone 12": 35000,
    "iPhone 11": 25000,
}

def calculate_score(listing: OLXListing, analysis: IPhoneAnalysis) -> float:
    """
    Calculates a score for a listing based on various factors.
    Base score is 100.
    """
    score = 50.0 # Start with a neutral score
    
    # 1. Price vs Market (Max +/- 30 points)
    # Find base price for the model
    base_price = 50000 # Default if model not found
    for model, price in MARKET_PRICES.items():
        if model.lower() in analysis.model.lower():
            base_price = price
            break
            
    price_diff_percent = (listing.price - base_price) / base_price
    # If listing is cheaper, add points. If more expensive, subtract.
    score -= price_diff_percent * 100 
    
    # 2. Battery Health (Max +/- 10 points)
    if analysis.battery_health:
        if analysis.battery_health >= 95:
            score += 10
        elif analysis.battery_health >= 90:
            score += 5
        elif analysis.battery_health < 85:
            score -= 10
            
    # 3. Completeness (Max +15 points)
    if analysis.has_box: score += 5
    if analysis.has_bill: score += 5
    if analysis.has_charger: score += 5
    
    # 4. Repairs (Max -20 points)
    if analysis.repair_history and ("screen change" in analysis.repair_history.lower() or "replaced" in analysis.repair_history.lower()):
        score -= 20
        
    # 5. Condition Score from Gemini (Max +10 points)
    score += (analysis.condition_score - 5) * 2
    
    return round(max(0, min(100, score)), 2)

def rank_listings(analyzed_data: List[tuple[OLXListing, IPhoneAnalysis]]) -> List[RankedListing]:
    """
    Ranks a list of analyzed listings.
    """
    ranked = []
    for listing, analysis in analyzed_data:
        score = calculate_score(listing, analysis)
        
        # Generate reasoning
        reason = f"Model: {analysis.model}. "
        if score > 80:
            reason += "Excellent deal based on price and condition."
        elif score > 60:
            reason += "Fair deal. Check battery/repairs."
        else:
            reason += "Higher price or significant repairs/wear noted."
            
        # Determine if it's relevant to buy right now.
        # It's relevant if it has a good score AND no pending critical questions.
        relevant = False
        if score >= 60 and len(analysis.questions_for_seller) == 0:
            relevant = True
            
        ranked.append(RankedListing(
            listing=listing,
            analysis=analysis,
            overall_score=score,
            rank=0, # Will be set after sorting
            recommendation_reason=reason,
            relevant_to_buy=relevant
        ))
        
    # Sort by score descending
    ranked.sort(key=lambda x: x.overall_score, reverse=True)
    
    # Set ranks
    for i, item in enumerate(ranked):
        item.rank = i + 1
        
    return ranked
