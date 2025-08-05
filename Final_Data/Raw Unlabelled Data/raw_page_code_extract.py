# Extracts the whole page of  from the website and saves it in the folder named raw w.r.t to books and chapters

import requests
from bs4 import BeautifulSoup
import json
import time
import os

# Target path where you want to save the file
output_dir = r"C:/Users/USER/OneDrive/Desktop/NLP/raw"
os.makedirs(output_dir, exist_ok=True)

def save_frame_content(sarga_num, all_verses):
    frame_url = f"https://valmikiramayan.net/utf8/yuddha/sarga{sarga_num}/yuddhasans{sarga_num}.htm"
    print(f"\n📥 Fetching Chapter {sarga_num} from {frame_url}...")

    try:
        response = requests.get(frame_url)
        response.raise_for_status()

        # Save raw HTML (optional for debugging)
        html_filename = os.path.join(output_dir, f"yuddha_sarga_{sarga_num}_raw.html")
        with open(html_filename, "w", encoding="utf-8") as f:
            f.write(response.text)
        print(f"✅ Saved raw HTML to {html_filename}")

        # Parse the HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        tables = soup.find_all('table')

        verse_num = 1
        for table in tables:
            rows = table.find_all("tr")
            if len(rows) == 2:
                text = rows[0].get_text(strip=True, separator=" ")
                translation = rows[1].get_text(strip=True, separator=" ")

                all_verses.append({
                    "book": "Bala Kanda",
                    "chapter": sarga_num,
                    "verse": verse_num,
                    "text": text,
                    "translation": translation
                })
                verse_num += 1

        print(f"📝 Extracted {verse_num - 1} verses from Chapter {sarga_num}")
        return True

    except requests.RequestException as e:
        print(f"❌ Request failed for Chapter {sarga_num}: {e}")
        return False

# Store all verses here
all_verses = []

# Loop over all chapters (1 to 77)
for sarga in range(93,100):
    success = save_frame_content(sarga, all_verses)
    time.sleep(0.5)  # be polite to server

# Save the result as JSON
json_path = os.path.join(output_dir, "bala_kanda_verses.json")
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(all_verses, f, indent=2, ensure_ascii=False)

print("\n🎉 DONE!")
print(f"📦 All {len(all_verses)} verses saved to: {json_path}")