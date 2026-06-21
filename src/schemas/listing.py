from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class OLXListing(BaseModel):
    """Raw data extracted from OLX listing page."""
    id: Optional[str] = None
    title: str
    price: float
    description: str
    location: str
    url: str
    images: List[str] = []
    seller_name: Optional[str] = None
    date_posted: Optional[str] = None

class IPhoneAnalysis(BaseModel):
    """Structured data extracted by Gemini from listing text/images."""
    model: str = Field(description="Specific iPhone model, e.g., iPhone 15 Pro Max")
    storage: Optional[str] = Field(None, description="Storage capacity, e.g., 128GB, 256GB")
    battery_health: Optional[int] = Field(None, description="Battery health percentage as an integer")
    repair_history: Optional[str] = Field(None, description="Notes about any repairs mentioned")
    usage_duration: Optional[str] = Field(None, description="How long the phone was used")
    has_box: bool = False
    has_charger: bool = False
    has_bill: bool = False
    damage_indicators: List[str] = []
    condition_score: int = Field(ge=1, le=10, description="Overall condition score from 1-10")
    questions_for_seller: List[str] = []

class RankedListing(BaseModel):
    """Final output listing with score and analysis."""
    listing: OLXListing
    analysis: IPhoneAnalysis
    overall_score: float
    rank: int
    recommendation_reason: str
    relevant_to_buy: bool = False
