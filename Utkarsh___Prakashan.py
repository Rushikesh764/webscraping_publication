import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import re
import sys
import io
import os
import csv

# ---------------- ENCODING FIX ----------------
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    os.environ["PYTHONIOENCODING"] = "utf-8"

# ---------------- CONSTANTS ----------------
BASE_URL = "https://utkarshprakashan.com"
LISTING_URL = BASE_URL + "/collections/all?page="
CSV_FILE = "utkarsh_books.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

products = []
visited = set()

# ---------------- EXTRACT AUTHOR FROM DESCRIPTION ----------------
def extract_author_from_description(description):

    if not description:
        return ""

    match = re.search(r'Author\s*:\s*([^<]+)', description)

    if match:
        author = match.group(1).strip()

        if "लेखक" in author or "लेखिका" in author:
            author = author.split("लेखक")[0].split("लेखिका")[0].strip()

        return author

    return ""

# ---------------- SAFE REQUEST ----------------
def safe_get(url, retries=5):

    for attempt in range(retries):

        try:
            r = requests.get(url, headers=HEADERS, timeout=20)

            if r.status_code == 200:
                return r

            time.sleep(2)

        except:
            time.sleep(2)

    return None

# ---------------- CLEAN TITLE + AUTHOR ----------------
def clean_title_author(title):

    title = title.replace("by", "By")

    author = ""
    clean_title = title

    if " By " in title:
        parts = title.split(" By ", 1)
        clean_title = parts[0].strip()
        author = parts[1].strip()

    elif " - " in title:
        parts = title.rsplit(" - ", 1)
        clean_title = parts[0].strip()
        author = parts[1].strip()

    return clean_title, author

# ---------------- SHORT DESCRIPTION ----------------
def clean_description(text):

    if not text:
        return ""

    soup = BeautifulSoup(str(text), "html.parser")

    text = soup.get_text().strip()

    text = re.sub(r'\s+', ' ', text)

    short_desc = text[:120]

    if len(text) > 120:
        short_desc += "..."

    return short_desc

# ---------------- SAVE CSV ----------------
def save_csv():

    if products:

        df = pd.DataFrame(products)

        df.to_csv(
            CSV_FILE,
            index=False,
            encoding="utf-8-sig",
            quoting=csv.QUOTE_ALL
        )

# ---------------- STATUS ----------------
def status(page, processed, saved, skipped):

    print(
        f"\r📦 Page:{page} | Processed:{processed} | Saved:{saved} | Skipped:{skipped}",
        end="",
        flush=True
    )

# ---------------- MAIN ----------------

print("=" * 100)
print("🚀 UTKARSH PRAKASHAN SCRAPER STARTED")
print("=" * 100)

page = 1
processed = 0
saved = 0
skipped = 0

try:

    while True:

        url = f"{LISTING_URL}{page}"

        res = safe_get(url)

        if not res:
            break

        soup = BeautifulSoup(res.text, "html.parser")

        links = soup.select("a[href*='/products/']")

        product_links = []

        for a in links:

            href = a.get("href")

            if href and "/products/" in href:

                link = BASE_URL + href.split("?")[0]

                if link not in product_links:
                    product_links.append(link)

        if not product_links:
            break

        for product_url in product_links:

            if product_url in visited:
                continue

            visited.add(product_url)

            html = safe_get(product_url)

            if not html:
                skipped += 1
                continue

            processed += 1

            psoup = BeautifulSoup(html.text, "html.parser")

            # META TAGS
            title_meta = psoup.find("meta", property="og:title")
            desc_meta = psoup.find("meta", attrs={"name": "description"})
            image_meta = psoup.find("meta", property="og:image")
            price_meta = psoup.find("meta", property="og:price:amount")

            title_raw = title_meta["content"].strip() if title_meta else ""
            description = desc_meta["content"] if desc_meta else ""
            image = image_meta["content"] if image_meta else ""

            price = 0
            if price_meta:
                try:
                    price = float(price_meta["content"])
                except:
                    price = 0

            # CLEAN TITLE + AUTHOR
            title, author = clean_title_author(title_raw)

            # FALLBACK AUTHOR FROM DESCRIPTION
            if not author:
                author = extract_author_from_description(description)

            # SHORT BODY
            body_html = clean_description(description)

            handle = product_url.split("/")[-1]

            products.append({

                "Handle": handle,
                "Title": title,
                "Author": author,
                "Body": body_html,
                "Vendor": "Utkarsh Prakashan",
                "Product Category": "Media > Books > Print Books",
                "Type": "Books",
                "Tags": "",
                "Published": "TRUE",
                "Option1 Name": "Book cover type",
                "Option1 Value": "Paperback",
                "Variant SKU": f"UTKARSH-{handle.upper()[:20]}",
                "Variant Price": round(price * 0.75, 2),
                "Variant Compare At Price": price,
                "Variant Requires Shipping": "true",
                "Variant Taxable": "true",
                "Image Src": image,
                "Image Position": 1,
                "SEO Title": title,
                "Language": "Marathi",
                "Publisher": "उत्कर्ष प्रकाशन | utkarsh prakashan",
                "Status": "active",
                "Product URL": product_url

            })

            saved += 1

            status(page, processed, saved, skipped)

            time.sleep(0.4)

        save_csv()

        page += 1

except KeyboardInterrupt:

    save_csv()

except Exception as e:

    print("\n❌ Error:", e)

    save_csv()

print("\n")
print("=" * 100)
print(f"✅ DONE — {len(products)} BOOKS SAVED → {CSV_FILE}")
print("=" * 100)