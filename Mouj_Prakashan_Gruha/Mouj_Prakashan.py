import pandas as pd
from bs4 import BeautifulSoup
import time
import re
import os
import sys
import io

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from tqdm import tqdm  # Progress bar

# ---------------- ENCODING ----------------
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

# ---------------- CONFIG ----------------
BASE_URL = "https://moujprakashan.com"
CSV_FILE = "mouj_books.csv"

processed = 0
saved = 0
skipped = 0

# ---------------- BROWSER SETUP ----------------
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
wait = WebDriverWait(driver, 30)  # Increased wait for slow pages

# ---------------- GET CATEGORIES ----------------
def get_categories():
    print("🔍 Fetching categories...")
    driver.get(BASE_URL)
    time.sleep(3)
    soup = BeautifulSoup(driver.page_source, "html.parser")
    categories = []
    for a in soup.select(".product-categories a"):
        link = a.get("href")
        if link and "/product-category/" in link:
            categories.append(link)
    return list(set(categories))

# ---------------- SCROLL FUNCTION ----------------
def scroll_to_load():
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

# ---------------- CLEAN DESCRIPTION ----------------
def extract_body_html(soup):
    try:
        desc = soup.find("div", class_="woocommerce-Tabs-panel--description")
        if not desc:
            return ""
        for img in desc.find_all("img"):
            img.decompose()
        for tag in desc.find_all(True):
            tag.attrs = {}
        return str(desc).strip()
    except:
        return ""

# ---------------- AUTHOR ----------------
def extract_author(soup):
    try:
        row = soup.select_one("tr.woocommerce-product-attributes-item--attribute_pa_authorname td")
        return row.get_text(strip=True) if row else ""
    except:
        return ""

# ---------------- PRICE ----------------
def extract_price(soup):
    try:
        price_tag = soup.select_one("p.price")
        if not price_tag:
            return None
        text = price_tag.get_text()
        match = re.search(r"₹\s*([\d,]+)", text)
        if match:
            return int(match.group(1).replace(",", ""))
        return None
    except:
        return None

# ---------------- STATUS ----------------
def status_bar(cat, page, processed, saved, skipped):
    print(f"\r📦 {cat} | Page:{page} | Processed:{processed} | Saved:{saved} | Skipped:{skipped}", end="", flush=True)

# ---------------- MAIN ----------------
print("=" * 100)
print("🚀 FINAL MOUJ PRAKASHAN ADVANCED SCRAPER")
print("=" * 100)

categories = get_categories()

for cat_url in categories:
    cat_name = cat_url.split("/")[-2]
    page = 1
    print(f"\n\n📂 Category: {cat_name}")

    while True:
        url = cat_url + f"page/{page}/"
        driver.get(url)
        time.sleep(3)
        scroll_to_load()

        soup = BeautifulSoup(driver.page_source, "html.parser")
        links = soup.select("li.product a, .product a")
        product_links = list(set([a.get("href") for a in links if a.get("href")]))

        if not product_links:
            print(f"\n❌ No more products at page {page}")
            break

        print(f"\n🔎 Page {page} → {len(product_links)} products")

        # Progress bar for products
        for product_url in tqdm(product_links, desc=f"Scraping products (Page {page})"):
            retries = 2
            for attempt in range(retries):
                try:
                    driver.get(product_url)
                    time.sleep(2)
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "h1.product_title")))
                    psoup = BeautifulSoup(driver.page_source, "html.parser")
                    break
                except:
                    if attempt == retries - 1:
                        skipped += 1
                        status_bar(cat_name, page, processed, saved, skipped)
                        psoup = None
                        break
                    time.sleep(2)
            
            if not psoup:
                continue

            processed += 1

            # Extract fields safely
            try:
                title_tag = psoup.select_one("h1.product_title")
                title = title_tag.get_text(strip=True) if title_tag else ""
            except:
                title = ""

            try:
    # Try og:image first
                img_meta = psoup.select_one("meta[property='og:image']")
                if img_meta and img_meta.get("content"):
                   imgsrc = img_meta["content"]
                else:
        # Fallback: first product image in gallery
                  img_tag = psoup.select_one("a.ip-product-image-link img")
                  imgsrc = img_tag["src"] if img_tag and img_tag.get("src") else ""
            except:
               imgsrc = ""

            try:
                actual_price = extract_price(psoup)
                if actual_price:
                    compare_price = actual_price
                    sale_price = round(actual_price * 0.75)
                else:
                    compare_price = ""
                    sale_price = ""
            except:
                compare_price = ""
                sale_price = ""

            try:
                author = extract_author(psoup)
            except:
                author = ""

            try:
                sku_tag = psoup.select_one(".sku")
                sku = sku_tag.get_text(strip=True) if sku_tag else ""
            except:
                sku = ""

            try:
                body_html = extract_body_html(psoup)
            except:
                body_html = ""

            handle = product_url.split("/")[-2]

            row = {
                "Handle": handle,
                "Title": title,
                "Author": author,
                "Body": body_html,
                "Vendor": "Mouj Prakashan",
                "Product Category": "Media > Books > Print Books",
                "Type": "Books",
                "Tags": "",
                "Published": "TRUE",
                "Option1 Name": "Book cover type",
                "Option1 Value": "Paperback",
                "Variant SKU": sku if sku else f"MOUJ-{handle.upper()}",
                "Variant Price": sale_price,
                "Variant Compare At Price": compare_price,
                "Variant Requires Shipping": "true",
                "Variant Taxable": "true",
                "Image Src": imgsrc,
                "Image Position": 1,
                "SEO Title": title,
                "Language": "Marathi",
                "Publisher": "मौज प्रकाशन | Mouj Prakashan",
                "Status": "active",
                "Product URL": product_url,
            }

            # ✅ Save immediately
            try:
                df = pd.DataFrame([row])
                df.to_csv(
                    CSV_FILE,
                    mode="a",
                    header=not os.path.exists(CSV_FILE),
                    index=False,
                    encoding="utf-8-sig",
                )
                saved += 1
            except:
                skipped += 1

            status_bar(cat_name, page, processed, saved, skipped)

        page += 1

print("\n")
print("=" * 100)
print(f"✅ DONE — {saved} BOOKS SAVED → {CSV_FILE} | Skipped: {skipped}")
print("=" * 100)

driver.quit()