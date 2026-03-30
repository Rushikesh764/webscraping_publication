import requests
import pandas as pd
from bs4 import BeautifulSoup
import time
import re
import sys
import io
import os

# ---------------- ENCODING FIX ----------------
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
    os.environ["PYTHONIOENCODING"] = "utf-8"

# ---------------- CONSTANTS ----------------
BASE_URL = "https://saketprakashan.in"
LISTING_URL = BASE_URL + "/marathi-books-2/page/"
CSV_FILE = "correcggtttgggt_csv.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

products = []

# ---------------- SAFE REQUEST ----------------
def safe_get(url, retries=5):

    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=20)

            if r.status_code == 200:
                return r

            time.sleep(3)

        except:
            time.sleep(3)

    return None


# ---------------- PARSE META DESCRIPTION ----------------
def parse_meta_description(text):

    price = ""
    pages = ""
    author = ""
    isbn = ""

    if text:

        p = re.search(r"₹\s*([\d,]+)", text)
        if p:
            price = p.group(1).replace(",", "")

        pg = re.search(r"(\d+)\s*Pages", text, re.I)
        if pg:
            pages = pg.group(1)

        a = re.search(r"AUTHOR\s*[:-]\s*(.*?)(?:ISBN|$)", text, re.I)
        if a:
            author = a.group(1).strip()

        i = re.search(r"ISBN\s*[:-]\s*([\d-]+)", text)
        if i:
            isbn = i.group(1)

    return price, pages, author, isbn


# ---------------- DESCRIPTION CLEANER ----------------
def extract_body_html(soup):

    desc = soup.find("div", class_="woocommerce-Tabs-panel--description")

    if not desc:
        return ""

    for img in desc.find_all("img"):
        img.decompose()

    for tag in desc.find_all(True):
        tag.attrs = {}

    return str(desc).strip()


# ---------------- SAVE CSV ----------------
def save_csv():

    if products:

        df = pd.DataFrame(products)

        df.to_csv(
            CSV_FILE,
            index=False,
            encoding="utf-8-sig"
        )


# ---------------- STATUS BAR ----------------
def status(page, processed, saved, skipped):

    print(
        f"\r📦 Page:{page} | Processed:{processed} | Saved:{saved} | Skipped:{skipped}",
        end="",
        flush=True
    )


# ---------------- MAIN ----------------

print("=" * 100)
print("🚀 SAKET PRAKASHAN SCRAPER STARTED")
print("=" * 100)

page = 1
processed = 0
saved = 0
skipped = 0

try:

    while True:

        url = f"{LISTING_URL}{page}/"

        res = safe_get(url)

        if not res:
            break

        soup = BeautifulSoup(res.text, "html.parser")

        links = soup.select("li.product a.woocommerce-LoopProduct-link")

        if not links:
            break

        for a in links:

            product_url = a["href"]

            html = safe_get(product_url)

            if not html:
                skipped += 1
                continue

            processed += 1

            psoup = BeautifulSoup(html.text, "html.parser")

            # TITLE
            title_meta = psoup.find("meta", property="og:title")
            title = title_meta["content"].strip() if title_meta else ""

            # IMAGE
            image_meta = psoup.find("meta", property="og:image")
            imgsrc = image_meta["content"] if image_meta else ""

            # META DESCRIPTION
            desc_meta = psoup.find("meta", property="og:description")
            meta_text = desc_meta["content"] if desc_meta else ""

            price, pages, author, isbn = parse_meta_description(meta_text)

            # BODY
            body_html = extract_body_html(psoup)

            handle = product_url.split("/")[-2]

            products.append({

                "Handle": handle,
                "Title": title,
                "Author": author,
                "Body": body_html,
                "Vendor": "Saket Prakashan",
                "Product Category": "Media > Books > Print Books",
                "Type": "Books",
                "Tags": "",
                "Published": "TRUE",
                "Option1 Name": "Book cover type",
                "Option1 Value": "Paperback",
                "Variant SKU": f"SAKET-{handle.upper()[:20]}",
                "Variant Price": price,
                "Variant Compare At Price": "",
                "Variant Requires Shipping": "true",
                "Variant Taxable": "true",
                "Image Src": imgsrc,
                "Image Position": 1,
                "SEO Title": title,
                "Language": "Marathi",
                "Publisher": "साकेत प्रकाशन | saket prakashan",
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