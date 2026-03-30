import re
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time

# --- STEP 1: Extract Book IDs from your downloaded offline file ---
def get_ids_from_local_file(filepath):
    print(f"--- Step 1: Reading local file '{filepath}' ---")
    try:
        # Open the downloaded JSON or HTML file
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
            
        # BookGanga IDs are long numbers (usually 18-20 digits)
        # This regex looks for 'BookId=123...' or 'details/123...' anywhere in the raw code
        matches = re.findall(r'(?:bookid=|details/|BookId=)(\d{15,22})', content, re.IGNORECASE)
        
        # Remove duplicates
        unique_ids = list(set(matches))
        print(f"=> Successfully found {len(unique_ids)} unique Book IDs inside the file!\n")
        return unique_ids
        
    except FileNotFoundError:
        print(f"CRITICAL ERROR: Could not find '{filepath}'.")
        print("Please ensure you downloaded the page and saved it in this exact folder with that exact name.")
        return []

# --- STEP 2: Extract Data from Individual Book Pages ---
def scrape_book_details(book_id):
    # Construct the direct URL bypassing the search grid entirely
    book_url = f"https://www.bookganga.com/eBooks/Books/details/{book_id}"
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    try:
        response = requests.get(book_url, headers=headers, timeout=15)
        if response.status_code != 200:
            return None
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        block = soup.find('div', class_='BookDetailsMain')
        if not block:
            return None 

        # 1. Title & Handle
        title_tag = block.find('div', class_='BookDetails_Title')
        title = title_tag.text.strip() if title_tag else "Unknown Title"
        
        handle = re.sub(r'[^a-zA-Z0-9\u0900-\u097F]+', '-', title).strip('-').lower()
        if not handle: handle = f"book-{book_id}"
        
        # 2. Raw Text for Regex extraction
        text_content = block.get_text(separator=' | ')
        
        # 3. Meta Information Defaults
        author, publisher, categories, pages, weight, binding = "Unknown", "Continental Prakashan", "Books", "0", "", "Paperback"
        
        author_tag = block.find(lambda t: t.name == 'div' and 'of Author:' in t.text)
        if author_tag and len(author_tag.find_all('a')) >= 2: author = author_tag.find_all('a')[1].text.strip()
        
        pub_tag = block.find(lambda t: t.name == 'div' and 'of Publication:' in t.text)
        if pub_tag and len(pub_tag.find_all('a')) >= 2: publisher = pub_tag.find_all('a')[1].text.strip()
            
        cat_tag = block.find(lambda t: t.name == 'div' and 'of Category:' in t.text)
        if cat_tag: categories = ", ".join([c.text.strip() for c in cat_tag.find_all('a')[1:]])
        
        pages_match = re.search(r'Pages:\s*(\d+)', text_content)
        if pages_match: pages = pages_match.group(1)
            
        weight_match = re.search(r'Weight:\s*([a-zA-Z0-9\s.]+)\|', text_content)
        if weight_match: weight = weight_match.group(1).strip()
            
        binding_match = re.search(r'Binding:\s*\|\s*([a-zA-Z\s]+)\|', text_content)
        if binding_match: binding = binding_match.group(1).strip()

        # HTML Description integrating extra data
        body_html = f"<p><strong>Categories:</strong> {categories}</p><p><strong>Weight:</strong> {weight}</p><p><strong>Binding:</strong> {binding}</p>"

        # 4. Pricing & Custom 25% Logic
        price, compare_price = "0", "0"
        
        discount_tag = block.find('b', class_='Discount')
        price_tag = block.find('b', itemprop='price')

        if discount_tag:
            compare_price = re.sub(r'[^\d.]', '', discount_tag.text)
        elif price_tag:
            compare_price = re.sub(r'[^\d.]', '', price_tag.get('content') or price_tag.text)
            
        try:
            mrp_float = float(compare_price)
            if mrp_float >= 100:
                price = str(round(mrp_float * 0.75, 2)) # Applies your 25% OFF logic
            else:
                price = compare_price
        except ValueError:
            price = compare_price 

        # 5. Image
        image_src = ""
        img_tag = block.find('img', itemprop='image')
        if img_tag:
            image_src = img_tag.get('data-src') or img_tag.get('src')
            if image_src and not image_src.startswith('http'):
                image_src = "https://www.bookganga.com" + image_src

        # 6. Map to Shopify Format
        return {
            'Handle': handle,
            'Title': title,
            'Body (HTML)': body_html,
            'Vendor': publisher,
            'Product Category': 'Books',
            'Type': 'Book',
            'Published': 'TRUE',
            'Variant Inventory Qty': '100',
            'Variant Inventory Policy': 'continue',
            'Variant Fulfillment Service': 'manual',
            'Variant Price': price,
            'Variant Compare At Price': compare_price,
            'Variant Requires Shipping': 'TRUE',
            'Variant Taxable': 'TRUE',
            'Image Src': image_src,
            'Image Position': '1',
            'Image Alt Text': title,
            'Author (product.metafields.custom.author)': author,
            'Pages (product.metafields.custom.pages)': pages,
            'Publisher (product.metafields.custom.publisher)': publisher,
            'Status': 'active',
            'Link': book_url
        }
        
    except Exception as e:
        print(f"      [!] Error processing Book ID {book_id}: {e}")
        return None

# --- Main Execution ---
if __name__ == "__main__":
    # Ensure this matches the name of the file you saved in Step 1
    local_file_name = "bookganga_grid.html" 
    
    # Run Step 1: Read the offline file
    book_ids = get_ids_from_local_file(local_file_name)
    
    if book_ids:
        scraped_data = []
        print("--- Step 2: Extracting Data Online for Each Book ---")
        
        for i, b_id in enumerate(book_ids, 1):
            print(f"[{i}/{len(book_ids)}] Extracting Details for ID: {b_id}")
            book_data = scrape_book_details(b_id)
            
            if book_data:
                scraped_data.append(book_data)
                
            time.sleep(0.5) # Pause to prevent IP block
            
        # Export to CSV
        if scraped_data:
            df = pd.DataFrame(scraped_data)
            df.to_csv('bookganga_continental_export.csv', index=False, encoding='utf-8-sig')
            print(f"\nSUCCESS! Exported {len(scraped_data)} books to 'bookganga_continental_export.csv'.")