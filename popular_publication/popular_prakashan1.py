import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import sys
import io
import os
import re

# ---------------- ENCODING FIX ----------------
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    os.environ["PYTHONIOENCODING"] = "utf-8"

# ---------------- CONFIG ----------------
BASE = "https://popularprakashan.com"

LANGUAGES = {
    "Marathi": BASE + "/mr/shop/page/",
    "English": BASE + "/en/shop/page/"
}

CSV_FILE = "popular_prakashan_books.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

products = []

# ---------------- SAFE REQUEST ----------------
def safe_get(url, retries=5):

    for i in range(retries):

        try:
            r = requests.get(url, headers=HEADERS, timeout=20)

            if r.status_code == 200:
                return r

            time.sleep(2)

        except:
            time.sleep(2)

    return None


# ---------------- PARSE TITLE + AUTHOR ----------------
def parse_title_author(title):

    title = title.replace("Popular Prakashan | Marathi","")
    title = title.replace("Popular Prakashan | English","")

    title = title.strip()

    book_title = ""
    author = ""

    if ":" in title:

        parts = title.split(":")

        book_title = parts[0].strip()
        author = parts[1].strip()

    elif "-" in title:

        parts = title.split("-")

        book_title = parts[0].strip()
        author = parts[1].strip()

    else:

        book_title = title

    return book_title, author


# ---------------- EXTRACT PRICE ----------------
def extract_prices(soup):

    selling_price = ""
    compare_price = ""

    price_block = soup.select_one(".price-single .price")

    if not price_block:
        price_block = soup.select_one("p.price")

    if not price_block:
        return "", ""

    # ORIGINAL PRICE (MRP)
    del_price = price_block.select_one("del bdi")

    if del_price:
        compare_price = del_price.get_text(strip=True)

    # SELLING PRICE (last price)
    all_prices = price_block.select("bdi")

    if all_prices:
        selling_price = all_prices[-1].get_text(strip=True)

    # CLEAN ₹
    selling_price = selling_price.replace("₹","").replace(",","")
    compare_price = compare_price.replace("₹","").replace(",","")

    if not compare_price:
        compare_price = selling_price

    return selling_price, compare_price
# ---------------- DESCRIPTION CLEAN ----------------
def extract_body_html(soup):

    desc = soup.select_one("#tab-description")

    if not desc:
        return ""

    paragraphs = desc.find_all("p")

    text_list = []

    for p in paragraphs:
        txt = p.get_text(strip=True)
        if txt:
            text_list.append(txt)

    # join everything into one line
    body = " ".join(text_list)

    return body


# ---------------- SAVE CSV ----------------
def save_csv():

    if products:

        df = pd.DataFrame(products)

        df.to_csv(
            CSV_FILE,
            index=False,
            encoding="utf-8-sig"
        )


# ---------------- STATUS ----------------
def status(lang,page,found,processed,saved,skipped):

    print(
        f"\r📚 {lang} | Page:{page} | Found:{found} | "
        f"Processed:{processed} | Saved:{saved} | Skipped:{skipped}",
        end="",
        flush=True
    )


# ---------------- SCRAPER START ----------------
print("="*90)
print("🚀 POPULAR PRAKASHAN SCRAPER STARTED")
print("="*90)

processed = 0
saved = 0
skipped = 0

try:

    for language, LISTING_URL in LANGUAGES.items():

        page = 1

        while True:

            print(f"\n🔎 Scraping {language} Page {page}")

            url = f"{LISTING_URL}{page}/"

            res = safe_get(url)

            if not res:
                break

            soup = BeautifulSoup(res.text,"html.parser")

            links = soup.select("li.product a.woocommerce-LoopProduct-link")

            if not links:
                break

            found = len(links)

            for a in links:

                product_url = a["href"]

                html = safe_get(product_url)

                if not html:
                    skipped += 1
                    status(language,page,found,processed,saved,skipped)
                    continue

                processed += 1

                psoup = BeautifulSoup(html.text,"lxml")

                # TITLE
                title_meta = psoup.find("meta",property="og:title")

                title_raw = title_meta["content"].strip() if title_meta else ""

                title, author = parse_title_author(title_raw)

                # IMAGE
                img_meta = psoup.find("meta",property="og:image")

                imgsrc = img_meta["content"] if img_meta else ""

                # PRICE
                selling_price, cost_price = extract_prices(psoup)

                # DESCRIPTION
                body_html = extract_body_html(psoup)

                handle = product_url.split("/")[-2]
                if product_url in [p["Product URL"] for p in products]:
                    continue

                products.append({

                    "Handle": handle,
                    "Title": title,
                    "Author": author,
                    "Body": body_html,
                    "Vendor": "Popular Prakashan",
                    "Product Category": "Media > Books > Print Books",
                    "Type": "Books",
                    "Tags": "",
                    "Published": "TRUE",
                    "Option1 Name": "Book cover type",
                    "Option1 Value": "Paperback",
                    "Variant SKU": f"POPULAR-{handle.upper()[:20]}",
                    "Variant Price": selling_price,
                    "Variant Compare At Price": cost_price,
                    "Variant Requires Shipping": "true",
                    "Variant Taxable": "true",
                    "Image Src": imgsrc,
                    "Image Position": 1,
                    "SEO Title": title,
                    "Language": language,
                    "Publisher": "Popular Prakashan",
                    "Status": "active",
                    "Product URL": product_url

                })

                saved += 1

                status(language,page,found,processed,saved,skipped)

                time.sleep(0.4)

            save_csv()

            page += 1


except KeyboardInterrupt:

    save_csv()

except Exception as e:

    print("\n❌ Error:",e)

    save_csv()


print("\n")
print("="*90)
print(f"✅ DONE — {len(products)} BOOKS SAVED → {CSV_FILE}")
print("="*90)