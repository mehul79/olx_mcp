import json
import subprocess
import os
from typing import Dict, Any
from src.schemas.listing import OLXListing, IPhoneAnalysis

def extract_iphone_details(listing: OLXListing) -> IPhoneAnalysis:
    """
    Uses Gemini CLI to extract structured iPhone details from a listing's 
    title, description, and potentially images.
    """
    
    prompt = f"""
    Analyze the following OLX India iPhone listing and extract structured details.
    
    CRITICAL INSTRUCTIONS:
    1. The description may be in "Hinglish" (Hindi written in English alphabet, e.g., "battery health 85 hai", "display pe scratch nahi hai"). You MUST translate and interpret this correctly before extracting details.
    2. Based on missing information, generate `questions_for_seller`. You MUST strictly follow this priority order when adding questions:
       Priority 1: "What is the battery health?" (Only if missing or unclear)
       Priority 2: "Do you have the original box and charger?" (Only if not explicitly mentioned)
       Priority 3: "Has the battery or display ever been replaced or repaired?" (Only if repair history is unknown)
       Only add questions that are NOT answered in the description. Do not generate generic questions outside this list unless absolutely critical.
    
    Title: {listing.title}
    Price: {listing.price}
    Description: {listing.description}
    
    Extract the following fields in JSON format:
    - model: (e.g., "iPhone 13", "iPhone 15 Pro")
    - storage: (e.g., "128GB", "256GB")
    - battery_health: (Integer percentage, null if not mentioned)
    - repair_history: (Any mention of screen change, battery replacement, etc. null if unknown)
    - usage_duration: (How old is the phone?)
    - has_box: (Boolean)
    - has_charger: (Boolean)
    - has_bill: (Boolean)
    - damage_indicators: (List of physical issues, empty list if none)
    - condition_score: (Integer 1-10 based on description)
    - questions_for_seller: (List of important questions based strictly on the priority instructions above)
    
    JSON Output:
    """

    # Write prompt to a temporary file to avoid shell escaping/length issues
    temp_prompt_path = f"temp_prompt_{listing.id or 'manual'}.txt"
    with open(temp_prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)

    try:
        # Using Gemini CLI to process the prompt from file
        # IMPORTANT: We use -p and specify the file path with @ prefix
        # Convert command to string for better shell=True compatibility on Windows
        command = f'gemini -p "@{temp_prompt_path}" -o json'
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            shell=True
        )
            
        # Parse the CLI wrapper JSON
        try:
            cli_output = json.loads(result.stdout.strip())
        except json.JSONDecodeError as je:
            print(f"FAILED TO PARSE CLI OUTPUT: {result.stdout[:500]}")
            raise je

        output_text = cli_output.get("response", "").strip()
        if not output_text:
            print(f"GEMINI RETURNED EMPTY RESPONSE. RAW: {cli_output}")
            raise ValueError("Empty response from Gemini")
        
        # Cleanup potential markdown markers inside the response field
        if "```json" in output_text:
            output_text = output_text.split("```json")[1].split("```")[0].strip()
        
        try:
            data = json.loads(output_text)
            return IPhoneAnalysis(**data)
        except json.JSONDecodeError as je:
            print(f"FAILED TO PARSE GEMINI JSON: {output_text[:500]}")
            raise je
        
    except Exception as e:
        print(f"Error during Gemini extraction: {e}")
        # Return a default/empty analysis if extraction fails
        return IPhoneAnalysis(
            model="Unknown",
            condition_score=1,
            questions_for_seller=["Could not parse listing. Manual check required."]
        )
    finally:
        # Cleanup temp file always
        if os.path.exists(temp_prompt_path):
            try:
                os.remove(temp_prompt_path)
            except Exception as cleanup_err:
                print(f"Failed to cleanup temp file: {cleanup_err}")
