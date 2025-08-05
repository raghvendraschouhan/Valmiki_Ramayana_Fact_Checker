import requests
import json
import time
import os
import re
import sys

# === CONFIGURATION ===
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_API_KEY = "" #Enter your own API Key from https://console.groq.com/keys
MODEL = "gemma2-9b-it"  # Using the Gemma2-9b-it model

INPUT_JSON_PATH = r"YuddhaKanda.json"  # Path to input JSON
OUTPUT_JSON_PATH = "generated_statements_output_YuddhaKanda.json" # Change it to the desired output path

# Control parameters for verse selection
START_BOOK = "YuddhaKanda"  # Set this to filter by book
START_CHAPTER = 1
START_VERSE = 1
END_BOOK = "YuddhaKanda"    # Set this to filter by book
END_CHAPTER = 128            # Set this
END_VERSE = 106          # Set this

HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {GROQ_API_KEY}"
}

# === Debugging flag ===
DEBUG = False  # Set to True to see detailed output at each step

# === Clean Translation ===
def clean_translation(text):
    if DEBUG:
        print(f"\n📝 ORIGINAL TEXT: '{text}'")
    
    text = text.replace("\n", " ")
    text = re.sub(r"\[\d+-\d+-\d+\]", "", text)
    text = re.sub(r'^\d+[;\d]\.\s', '', text)
    text = re.sub(r'[^a-zA-Z0-9\s.,;!?-]', '', text)
    text = ' '.join(text.split())
    
    if DEBUG:
        print(f"🧹 CLEANED TEXT: '{text}'")
    
    return text.strip()


# === Load Input Verses ===
with open(INPUT_JSON_PATH, "r", encoding="utf-8") as f:
    verses = json.load(f)

# Function to compare verse positions
def is_verse_in_range(verse):
    book = verse.get("book", "")
    chapter = int(verse.get("chapter", 0))
    verse_num = int(verse.get("verse", 0))
    
    # Compare with start position
    if book < START_BOOK:
        return False
    if book == START_BOOK and chapter < START_CHAPTER:
        return False
    if book == START_BOOK and chapter == START_CHAPTER and verse_num < START_VERSE:
        return False
    
    # Compare with end position
    if book > END_BOOK:
        return False
    if book == END_BOOK and chapter > END_CHAPTER:
        return False
    if book == END_BOOK and chapter == END_CHAPTER and verse_num > END_VERSE:
        return False
    
    return True

# Filter verses between start and end positions, regardless of their order in the file
filtered_verses = [v for v in verses if is_verse_in_range(v)]

# Sort verses by book, chapter, and verse number for ordered processing
filtered_verses.sort(key=lambda v: (v["book"], int(v["chapter"]), int(v["verse"])))

if os.path.exists(OUTPUT_JSON_PATH):
    with open(OUTPUT_JSON_PATH, "r", encoding="utf-8") as f:
        try:
            output_data = json.load(f)
        except json.JSONDecodeError:
            print("⚠ Warning: Output file is empty or corrupted. Starting fresh.")
            output_data = []
else:
    output_data = []

# Set of already processed references
existing_refs = set((item["book"], item["chapter"], item["verse"]) for item in output_data)


# === Prompt Generator ===
def create_prompt(verse):
    cleaned_translation = clean_translation(verse.get('translation', ''))
    prompt = f"""
Generate training data for a fact-checking model based strictly on the Valmiki Ramayana.

BOOK: {verse['book']}
CHAPTER: {verse['chapter']}
VERSE: {verse['verse']}
CONTENT: {cleaned_translation}

Instructions:
- Generate exactly 10 true and 10 false statements based only on the verse content above.
- Each statement must be completely independent and standalone without referencing the original verse or other statements.
- NEVER use phrases like "the verse mentions" or "according to the verse" or similar self-referential language.
- Each statement should read like a natural factual claim about Ramayana that can be evaluated independently.
- True statements must accurately represent the content from the verse without using the same phrasing.
- False statements should appear plausible but contain factual inaccuracies based on what the verse actually says.
- Vary your phrasing and sentence structures - avoid repetitive patterns.
- Each statement should be 10 to 20 words in length and be complete, grammatical sentences.
- For true statements, focus on the actions, characters, emotions, and events in the verse.
- For false statements, introduce plausible alterations to who did what, how events occurred, or outcomes.
- IMPORTANT: Ensure proper spacing between all words in your statements.
- Output only valid JSON in the exact format below.

Format:
{{
  "book": "{verse['book']}",
  "chapter": "{verse['chapter']}",
  "verse": "{verse['verse']}",
  "statements": [
    {{"statement": "[true statement 1]", "label": "true"}},
    ...
    {{"statement": "[false statement 20]", "label": "false"}}
  ]
}}

Do not wrap JSON in code blocks or markdown. Output only the raw JSON and nothing else.
"""
    if DEBUG:
        print("\n🔶 GENERATED PROMPT 🔶")
        print(prompt[:300] + "...")  # Print just the beginning of the prompt to avoid clutter
    
    return prompt


# Function to extract JSON from response text
def extract_json_from_response(text):
    if DEBUG:
        print("\n📥 RAW API RESPONSE 📥")
        print(text[:500] + "..." if len(text) > 500 else text)
    
    # Remove markdown code blocks if present
    text = re.sub(r'(?:json)?\s*', '', text)
    text = re.sub(r'\s*$', '', text)
    
    # Try to find JSON starting with curly brace
    json_match = re.search(r'(\{.*\})', text, re.DOTALL)
    if json_match:
        return json_match.group(1)
    
    clean_text = text.strip()
    
    if DEBUG:
        print("\n🧩 EXTRACTED JSON TEXT 🧩")
        print(clean_text[:500] + "..." if len(clean_text) > 500 else clean_text)
    
    return clean_text


# Function to fix spacing issues in statements
def normalize_statements(generated_json):
    """Ensure statements have proper spacing between words"""
    if DEBUG:
        print("\n⚙ NORMALIZING STATEMENTS ⚙")
        
    if "statements" in generated_json:
        for i, item in enumerate(generated_json["statements"]):
            if "statement" in item:
                # Fix spaces in statements by ensuring words are properly separated
                original_text = item["statement"]
                
                # Check for specific patterns of missing spaces
                # Case 1: Fix "RamaobservedBharata" pattern (lowercase followed by uppercase)
                text = re.sub(r'([a-z])([A-Z])', r'\1 \2', original_text)
                
                # Case 2: Fix instances where consecutive proper nouns are joined
                # e.g., "RamaBharata" -> "Rama Bharata"
                text = re.sub(r'([A-Z][a-z]+)([A-Z])', r'\1 \2', text)
                
                # Remove any double spaces that might be created
                text = re.sub(r'\s+', ' ', text).strip()
                
                if DEBUG and text != original_text:
                    print(f"Statement {i+1}:")
                    print(f"  BEFORE: '{original_text}'")
                    print(f"  AFTER:  '{text}'")
                
                item["statement"] = text
    
    return generated_json


# === Process Each Verse ===
total_verses = len(filtered_verses)
if total_verses == 0:
    print(f"⚠ Warning: No verses found in range {START_BOOK} {START_CHAPTER}:{START_VERSE} to {END_BOOK} {END_CHAPTER}:{END_VERSE}")
else:
    print(f"🔍 Found {total_verses} verses to process in specified range")

for idx, verse in enumerate(filtered_verses):
    ref_key = (verse["book"], verse["chapter"], verse["verse"])

    if ref_key in existing_refs:
        print(f"⏩ Skipped: {verse['book']} Chapter {verse['chapter']} Verse {verse['verse']} (already exists)")
        continue

    print(f"\n[{idx+1}/{total_verses}] Processing: {verse['book']} Chapter {verse['chapter']}, Verse {verse['verse']}...")

    prompt = create_prompt(verse)
    
    # Format the request for Groq API (OpenAI-compatible format)
    data = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": "You are a helpful assistant that generates JSON data based on provided verses from the Valmiki Ramayana."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 1000
    }

    try:
        response = requests.post(GROQ_API_URL, headers=HEADERS, json=data)
        response.raise_for_status()
        result = response.json()

        # Extract response from Groq API format
        response_text = result["choices"][0]["message"]["content"]
        
        # Extract the JSON from the response
        json_text = extract_json_from_response(response_text)
        
        try:
            generated_json = json.loads(json_text)
            
            # Add normalization step here to fix spacing
            generated_json = normalize_statements(generated_json)
            
            output_data.append(generated_json)
            existing_refs.add(ref_key)
            print(f"✅ Success: {verse['book']} Chapter {verse['chapter']} Verse {verse['verse']}")

            with open(OUTPUT_JSON_PATH, "w", encoding="utf-8") as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)
                
        except json.JSONDecodeError as je:
            print(f"⚠ JSON parsing error: {je}")
            print(f"Problematic text: {json_text[:100]}...")
            
            # Create a debug file with the problematic response
            debug_file = f"debug_{verse['book']}{verse['chapter']}{verse['verse']}.txt"
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(response_text)
            print(f"📄 Full response saved to {debug_file} for debugging")
            
            # Ask if user wants to continue
            if input("Continue with next verse? (y/n): ").lower() != 'y':
                print("⛔ Stopping script as requested.")
                sys.exit(0)

    except Exception as e:
        print(f"❌ Error: {verse['book']} Chapter {verse['chapter']} Verse {verse['verse']} - {str(e)}")
        if input("Continue with next verse? (y/n): ").lower() != 'y':
            print("⛔ Stopping script as requested.")
            sys.exit(0)

    time.sleep(4)  # Rate limit

print("✅ Processing complete!")