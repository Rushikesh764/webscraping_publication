import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from urllib.parse import urljoin

def get_book_links_from_category(category_url):
    book_links = []
    page_number = 1
    base_domain = "https://www.majesticreaders.com"
    base_url = category_url.split('?')[0]
    
    print(f"\n--- Gathering Books from Category: {base_url} ---")
    
    while True:
        url = f"{base_url}?page={page_number}"
        print(f"Scanning Page {page_number}...")
        
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        
        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                print(" -> Reached the last page.")
                break
                
            soup = BeautifulSoup(response.text, 'html.parser')
            
            product_anchors = soup.find_all('a', href=re.compile(r'/book/\d+/'))
            
            if not product_anchors:
                print(" -> No more books found on this page.")
                break
                
            new_links_count = 0
            for tag in product_anchors:
                link = tag.get('href')
                if link:
                    full_link = urljoin(base_domain, link)
                    if full_link not in book_links:
                        book_links.append(full_link)
                        new_links_count += 1
            
            if new_links_count == 0:
                print(" -> No new unique links found. Stopping pagination.")
                break
                
            page_number += 1
            time.sleep(1) 
            
        except requests.exceptions.RequestException as e:
            print(f" -> Network error on page {page_number}: {e}")
            break
            
    return book_links

def scrape_book_page(book_url):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    
    try:
        response = requests.get(book_url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None
            
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # --- TITLE ---
        # Look for the Marathi title first, fallback to English if needed
        title_tag_marathi = soup.find('h3', class_='section-title-product')
        title_tag_english = soup.find('h4', class_='section-title-product')
        
        if title_tag_marathi and title_tag_marathi.text.strip():
            title = title_tag_marathi.text.strip()
        elif title_tag_english and title_tag_english.text.strip():
            title = title_tag_english.text.strip()
        else:
            # Fallback to standard H1 if the specific classes aren't found
            title_tag = soup.find('h1')
            title = title_tag.text.strip() if title_tag else 'Unknown Title'

        # --- HANDLE ---
        handle = re.sub(r'[^a-zA-Z0-9\u0900-\u097F]+', '-', title).strip('-').lower()
        if not handle:
            handle = f"book-{int(time.time())}" # Fallback handle
        
        # --- DESCRIPTION ---
        # The provided HTML doesn't show a description block, but we'll leave this here just in case.
        desc_tag = soup.find('div', id='description') or soup.find('div', class_='description')
        body_html = str(desc_tag).strip() if desc_tag else ''
        
        # --- PRICING ---
        price = "0"
        compare_price = "0"
        
        new_price_tag = soup.find('span', class_='price-p')
        old_price_tag = soup.find('span', class_='price-before-discount-p')
        
        if new_price_tag:
            price = re.sub(r'[^\d.]', '', new_price_tag.text)
        if old_price_tag:
            compare_price = re.sub(r'[^\d.]', '', old_price_tag.text)
        else:
            compare_price = price

        # --- AUTHOR ---
        author = "Unknown"
        # The author is inside an <a> tag with class 'book-author-title' which is inside an <h3>
        author_h3 = soup.find('h3', string=re.compile(r'Author\s*:', re.IGNORECASE))
        if author_h3:
            author_a = author_h3.find('a', class_='book-author-title')
            if author_a:
                author = author_a.text.strip()
        
        # Fallback for Author if structure slightly varies
        if author == "Unknown":
            author_links = soup.find_all('a', class_='book-author-title')
            for link in author_links:
                # Avoid grabbing the translator by mistake if they share the class
                if "authors/" in link.get('href', ''):
                    author = link.text.strip()
                    break

        # --- PUBLISHER & PAGES ---
        publisher = "Unknown"
        pages = "0"
        
        # They are structured inside <p> tags with bold labels
        features_div = soup.find('div', class_='col-md-8 p-t-5')
        if features_div:
            paragraphs = features_div.find_all('p')
            for p in paragraphs:
                strong_tag = p.find('strong')
                if strong_tag:
                    label = strong_tag.text.strip().lower()
                    
                    if 'publication:' in label:
                        # Publisher is usually wrapped in an <a> tag
                        pub_a = p.find('a')
                        if pub_a:
                             publisher = pub_a.text.strip()
                        else:
                            # Try to get raw text just in case there's no link
                            publisher = p.text.replace('Publication:', '').strip()
                            
                    elif 'pages:' in label:
                        # Extract numbers from the text
                        pages_text = p.text.replace('Pages:', '').strip()
                        pages = re.sub(r'[^\d]', '', pages_text)

        # --- IMAGE ---
        image_src = ""
        img_tag = soup.find('img', class_='product-detail-img product-detail zoom')
        if img_tag and img_tag.get('src'):
            image_src = img_tag.get('src').strip()
            # Ensure it is a full URL
            if not image_src.startswith("http"):
                 image_src = urljoin("https://www.majesticreaders.com", image_src)

        return {
            'Handle': handle,
            'Title': title,
            'Body (HTML)': body_html,
            'Vendor': publisher if publisher != "Unknown" else 'Majestic Readers',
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
        print(f" -> Error reading {book_url}: {e}")
        return None

if __name__ == "__main__":
    category_urls_to_scrape = [
        "https://www.majesticreaders.com/category/1/4/अनुवादित/all"
    ]
    
    all_books_to_scrape = []
    
    for url in category_urls_to_scrape:
        links = get_book_links_from_category(url)
        all_books_to_scrape.extend(links)
        
    all_books_to_scrape = list(set(all_books_to_scrape))
    print(f"\n=> Total unique books found: {len(all_books_to_scrape)}\n")
    
    # FOR TESTING: Injecting the specific URL you showed me to ensure it works
    test_url = "https://www.majesticreaders.com/book/16072/putting-women-first" # Assuming this is the handle based on the image
    if len(all_books_to_scrape) > 0 and test_url not in all_books_to_scrape:
         # I'll just use the first link we find for a test if I don't have the exact one
         pass
         
    if not all_books_to_scrape:
        print("Stopping script: No book links were found.")
    else:
        final_scraped_data = []
        print("--- Extracting Data for Each Book ---")
        
        for i, url in enumerate(all_books_to_scrape, 1):
            print(f"[{i}/{len(all_books_to_scrape)}] Processing: {url.split('/')[-1]}")
            book_data = scrape_book_page(url)
            
            if book_data:
                # Print a quick sanity check to the console
                if book_data['Author (product.metafields.custom.author)'] == 'Unknown' or book_data['Publisher (product.metafields.custom.publisher)'] == 'Unknown':
                     print(f"    [!] Warning: Missing Author or Publisher for {book_data['Title']}")
                     
                final_scraped_data.append(book_data)
                
            time.sleep(1) 
            
        if final_scraped_data:
            df = pd.DataFrame(final_scraped_data)
            df.to_csv('majestic_books_export.csv', index=False, encoding='utf-8-sig')
            print(f"\nSUCCESS! Exported {len(final_scraped_data)} books to 'majestic_books_export.csv'.")