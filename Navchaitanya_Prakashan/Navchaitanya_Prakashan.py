import requests
from bs4 import BeautifulSoup
import pandas as pd
import re
import time
import os

BASE_URL = "https://akshargranth.in"
CSV_FILE = "akshargranth_all_books.csv"
HEADERS = {"User-Agent": "Mozilla/5.0"}

visited_products = set()
all_data_count = 0

# ---------------- CATEGORY LINKS ----------------
category_urls = [
    "/collections/a-l-bhagwat-dharmik-jyotish-books",
    "/collections/charitra-atmacharitra-%E0%A4%9A%E0%A4%B0%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0-%E0%A4%86%E0%A4%A4%E0%A5%8D%E0%A4%AE%E0%A4%9A%E0%A4%B0%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0-%E0%A4%AA%E0%A5%81%E0%A4%B0%E0%A5%81%E0%A4%B7",
    "/collections/samajik-%E0%A4%B8%E0%A4%BE%E0%A4%AE%E0%A4%BE%E0%A4%9C%E0%A4%BF%E0%A4%95-social",
    "/collections/arogya-%E0%A4%86%E0%A4%B0%E0%A5%8B%E0%A4%97%E0%A5%8D%E0%A4%AF-health-1",
    "/collections/ahar-%E0%A4%86%E0%A4%B9%E0%A4%BE%E0%A4%B0-%E0%A4%B5%E0%A4%BF%E0%A4%B7%E0%A4%AF%E0%A4%95-diet",
    "/collections/vinodi-%E0%A4%B5%E0%A4%BF%E0%A4%A8%E0%A5%8B%E0%A4%A6%E0%A5%80-%E0%A4%B8%E0%A4%BE%E0%A4%B9%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%AF-funny-books",
    "/collections/vidnyan-%E0%A4%B5%E0%A4%BF%E0%A4%9C%E0%A5%8D%E0%A4%9E%E0%A4%BE%E0%A4%A8-science-1",
    "/collections/kadambari-%E0%A4%95%E0%A4%BE%E0%A4%A6%E0%A4%82%E0%A4%AC%E0%A4%B0%E0%A5%80-novel",
    "/collections/katha-%E0%A4%95%E0%A4%A5%E0%A4%BE-stories",
    "/collections/lalit-%E0%A4%B2%E0%A4%B2%E0%A4%BF%E0%A4%A4-1",
    "/collections/kalavishayak",
    "/collections/chitrapat-vishayak",
    "/collections/sangit-%E0%A4%B8%E0%A4%82%E0%A4%97%E0%A5%80%E0%A4%A4-musical-1",
    "/collections/%E0%A4%9A%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%B0%E0%A4%95%E0%A4%B2%E0%A4%BE",
    "/collections/pakakala-%E0%A4%AA%E0%A4%BE%E0%A4%95%E0%A4%95%E0%A4%B2%E0%A4%BE-recipe-1",
    "/collections/vaicharik",
    "/collections/mahatma-gandhi-collection",
    "/collections/%E0%A4%B8%E0%A5%8D%E0%A4%A4%E0%A5%8D%E0%A4%B0%E0%A5%80%E0%A4%B5%E0%A4%BE%E0%A4%A6",
    "/collections/manasshastra",
    "/collections/itihas-%E0%A4%87%E0%A4%A4%E0%A4%BF%E0%A4%B9%E0%A4%BE%E0%A4%B8-history-1",
    "/collections/dharmik-%E0%A4%A7%E0%A4%BE%E0%A4%B0%E0%A5%8D%E0%A4%AE%E0%A4%BF%E0%A4%95-%E0%A4%85%E0%A4%A7%E0%A5%8D%E0%A4%AF%E0%A4%BE%E0%A4%A4%E0%A5%8D%E0%A4%AE%E0%A4%BF%E0%A4%95-spiritual",
    "/collections/%E0%A4%B8%E0%A4%82%E0%A4%A4%E0%A4%B8%E0%A4%BE%E0%A4%B9%E0%A4%BF%E0%A4%A4%E0%A5%8D%E0%A4%AF",
    "/collections/jyotish-%E0%A4%9C%E0%A5%8D%E0%A4%AF%E0%A5%8B%E0%A4%A4%E0%A4%BF%E0%A4%B7-astrology-1",
    "/collections/natak-ekankika",
    "/collections/children-s-books-marathi-%E0%A4%AC%E0%A4%BE%E0%A4%B2%E0%A4%B5%E0%A4%BE%E0%A4%99%E0%A5%8D%E0%A4%AE%E0%A4%AF",
]

# ---------------- INITIALIZE CSV ----------------
if not os.path.exists(CSV_FILE):
    df = pd.DataFrame(columns=[
        "Handle","Title","Author","Body","Vendor","Product Category","Type","Tags","Published",
        "Option1 Name","Option1 Value","Variant SKU","Variant Price","Variant Compare At Price",
        "Variant Requires Shipping","Variant Taxable","Image Src","Image Position","SEO Title",
        "Language","Publisher","Status","Product URL"
    ])
    df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")

# ---------------- SAFE GET ----------------
def safe_get(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        if r.status_code == 200:
            return r
    except:
        pass
    return None

# ---------------- EXTRACT TITLE AND AUTHOR ----------------
def extract_title_author(soup):
    """
    Extract title and author from product page soup.
    Priority: product__title > product__description > og:description
    Returns (title, author) or (None, None) if author missing
    """
    # 1️⃣ Check product__title first
    title_div = soup.find("div", class_="product__title")
    if title_div:
        text = title_div.get_text(" ", strip=True)
        match = re.search(r"\bby\b\s*(.+)$", text, re.I)
        if match:
            author = match.group(1).strip()
            title = text[:match.start()].strip()
            if author:
                return title, author

    # 2️⃣ Check product description
    desc_div = soup.find("div", class_="product__description rte quick-add-hidden")
    if desc_div:
        text = desc_div.get_text(" ", strip=True)
        match = re.search(r"\bby\b\s*(.+)$", text, re.I)
        if match:
            author = match.group(1).strip()
            title = text[:match.start()].strip()
            if author:
                return title, author

    # 3️⃣ Fallback: og:description
    og_desc = soup.find("meta", {"property": "og:description"})
    if og_desc:
        text = og_desc.get("content", "").strip()
        match = re.search(r"\bby\b\s*(.+)$", text, re.I)
        if match:
            author = match.group(1).strip()
            title = text[:match.start()].strip()
            if author:
                return title, author

    return None, None

# ---------------- SCRAPE PRODUCT ----------------
def scrape_product(url):
    global all_data_count
    if url in visited_products:
        return
    visited_products.add(url)

    res = safe_get(url)
    if not res:
        return

    soup = BeautifulSoup(res.text, "html.parser")

    # Extract title and author
    title, author = extract_title_author(soup)
    if not author:  # skip if no author
        return

    # Description
    desc_tag = soup.find("meta", {"property":"og:description"})
    desc = desc_tag["content"].strip() if desc_tag else ""

    # Prices
    sale_tag = soup.select_one(".price-item--sale")
    regular_tags = soup.select(".price-item--regular")
    
    sale_price = sale_tag.get_text(strip=True).replace("Rs.","").replace(",","").strip() if sale_tag else ""
    compare_price_list = [float(r.get_text(strip=True).replace("Rs.","").replace(",","").strip()) for r in regular_tags if r.get_text(strip=True).strip()]
    compare_price = str(max(compare_price_list)) if compare_price_list else sale_price

    # Image
    img_tag = soup.select_one("meta[property='og:image']")
    imgsrc = img_tag['content'] if img_tag else ""

    # Handle & SKU
    handle = url.split("/")[-1]
    sku = f"AKSH-{handle.upper()[:20]}"

    row = {
        "Handle": handle,
        "Title": title,
        "Author": author,
        "Body": desc,
        "Vendor": "Akshargranth",
        "Product Category": "Media > Books > Print Books",
        "Type": author,
        "Tags": author,
        "Published": "TRUE",
        "Option1 Name": "Book cover type",
        "Option1 Value": "Paperback",
        "Variant SKU": sku,
        "Variant Price": sale_price,
        "Variant Compare At Price": compare_price,
        "Variant Requires Shipping": "true",
        "Variant Taxable": "true",
        "Image Src": imgsrc,
        "Image Position": 1,
        "SEO Title": title,
        "Language": "Marathi",
        "Publisher": "Akshargranth",
        "Status": "active",
        "Product URL": url
    }

    pd.DataFrame([row]).to_csv(CSV_FILE, mode="a", header=False, index=False, encoding="utf-8-sig")
    all_data_count += 1
    print(f"📦 {all_data_count} | {title} | {author} | Rs {sale_price} | Compare Rs {compare_price}")

# ---------------- SCRAPE CATEGORY ----------------
def scrape_category(cat_url):
    page = 1
    while True:
        print(f"\n🔎 SCANNING {cat_url} PAGE {page}...")
        res = safe_get(BASE_URL + cat_url + f"?page={page}")
        if not res:
            break

        soup = BeautifulSoup(res.text, "html.parser")
        links = soup.select("a[href*='/products/']")
        product_urls = set(BASE_URL + a.get("href").split("?")[0] for a in links if a.get("href") and "/products/" in a.get("href"))

        if not product_urls:
            break

        print(f"➡ Found {len(product_urls)} products on {cat_url} (page {page})")
        for pu in product_urls:
            scrape_product(pu)
            time.sleep(0.3)

        page += 1
        time.sleep(1)

# ---------------- RUN SCRAPER ----------------
print("\n========== START SCRAPING AKSHARGRANTH ==========\n")
for cu in category_urls:
    scrape_category(cu)

print("\n========== SCRAPING COMPLETE ==========")
print(f"Total unique products saved: {all_data_count}")