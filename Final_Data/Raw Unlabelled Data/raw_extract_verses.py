import os
import json
from bs4 import BeautifulSoup

def extract_data_from_html(html_content, book_name, sarga_num):
    soup = BeautifulSoup(html_content, 'html.parser')
    verses = []
    
    p_tags = soup.find_all('p')
    verse_index = 1
    current = {}
    
    for p in p_tags:
        if 'verloc' in p.get('class', []):  # New verse starts
            if current:  # Save previous verse
                verses.append({
                    "book": book_name,
                    "chapter": sarga_num,
                    "verse": str(verse_index),
                    "wordDictionary": current.get("pratipada", ""),
                    "translation": current.get("tat", "") + " " + current.get("comment", "")
                })
                verse_index += 1
                current = {}  # Reset for next verse
        elif 'pratipada' in p.get('class', []):
            current["pratipada"] = p.get_text(strip=True)
        elif 'tat' in p.get('class', []):
            current["tat"] = p.get_text(strip=True)
        elif 'comment' in p.get('class', []):
            current["comment"] = p.get_text(strip=True)
    
    # Add the last verse if needed
    if current:
        verses.append({
            "book": book_name,
            "chapter": sarga_num,
            "verse": str(verse_index),
            "wordDictionary": current.get("pratipada", ""),
            "translation": current.get("tat", "") + " " + current.get("comment", "")
        })

    return verses


def process_all_files(base_dir):
    # Dictionary to hold data organized by book
    books_data = {}
    
    # Walk through all directories
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.endswith('.html'):
                # Extract book name from directory path
                book_name = os.path.basename(root)
                
                # Initialize book data if not already present
                if book_name not in books_data:
                    books_data[book_name] = []
                
                # Extract sarga number from filename (e.g., "aranya_sarga_1_raw.html" -> 1)
                sarga_num = file.split('_')[2]
                
                # Read HTML content
                file_path = os.path.join(root, file)
                with open(file_path, 'r', encoding='utf-8') as f:
                    html_content = f.read()
                
                # Extract data from this file and add to the book's data
                file_data = extract_data_from_html(html_content, book_name, sarga_num)
                books_data[book_name].extend(file_data)
    
    return books_data

# Main execution
if __name__ == "_main_":
    #  You have run this manually for all 6 books, change path according to yours
    base_directory = r"C:\Users\USER\OneDrive\Desktop\NLP\raw\KishkindhaKanda"
    extracted_data = process_all_files(base_directory)
    
    # Create output directory if it doesn't exist
    output_dir = os.path.join(base_directory, 'KishkindhaKanda')
    os.makedirs(output_dir, exist_ok=True)
    
    # Save each book's data to a separate JSON file
    for book_name, verses in extracted_data.items():
        output_file = os.path.join(output_dir, f'{book_name}.json')
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(verses, f, ensure_ascii=False, indent=4)
        print(f"Saved {len(verses)} verses from {book_name} to {output_file}")
    
    print("\nExtraction complete. All books saved separately.")