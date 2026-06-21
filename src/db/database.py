import sqlite3
import json
from src.schemas.listing import OLXListing, IPhoneAnalysis, RankedListing

DB_PATH = "olx_iphones.db"

def init_db():
    """Initializes the database schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create Listings table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS listings (
        url TEXT PRIMARY KEY,
        title TEXT,
        price REAL,
        description TEXT,
        location TEXT,
        date_scraped DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create Analysis table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS analysis (
        url TEXT PRIMARY KEY,
        model TEXT,
        storage TEXT,
        battery_health INTEGER,
        repair_history TEXT,
        usage_duration TEXT,
        has_box BOOLEAN,
        has_charger BOOLEAN,
        has_bill BOOLEAN,
        condition_score INTEGER,
        overall_score REAL,
        recommendation_reason TEXT,
        relevant_to_buy BOOLEAN,
        questions TEXT,
        FOREIGN KEY (url) REFERENCES listings (url)
    )
    ''')
    
    conn.commit()
    conn.close()

def save_ranked_listing(ranked: RankedListing):
    """Saves a ranked listing and its analysis to the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Insert or replace listing
    cursor.execute('''
    INSERT OR REPLACE INTO listings (url, title, price, description, location)
    VALUES (?, ?, ?, ?, ?)
    ''', (
        ranked.listing.url,
        ranked.listing.title,
        ranked.listing.price,
        ranked.listing.description,
        ranked.listing.location
    ))
    
    # Insert or replace analysis
    cursor.execute('''
    INSERT OR REPLACE INTO analysis (
        url, model, storage, battery_health, repair_history, 
        usage_duration, has_box, has_charger, has_bill, 
        condition_score, overall_score, recommendation_reason,
        relevant_to_buy, questions
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        ranked.listing.url,
        ranked.analysis.model,
        ranked.analysis.storage,
        ranked.analysis.battery_health,
        ranked.analysis.repair_history,
        ranked.analysis.usage_duration,
        int(ranked.analysis.has_box),
        int(ranked.analysis.has_charger),
        int(ranked.analysis.has_bill),
        ranked.analysis.condition_score,
        ranked.overall_score,
        ranked.recommendation_reason,
        int(ranked.relevant_to_buy),
        json.dumps(ranked.analysis.questions_for_seller)
    ))
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
