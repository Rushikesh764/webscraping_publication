import requests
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

# ---------------- CONFIG ----------------
BASE_URL = "https://www.mehtapublishinghouse.com"
START_URL = BASE_URL
CSV_FILE = "mehta_books.csv"

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://www.google.com/"
}

visited_pages = set()
visited_books = set()

# ---------------- CSV ----------------
def create_csv():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow([
                "Handle","Title","Author","Body","Vendor","Product Category",
                "Type","Tags","Published","Option1 Name","Option1 Value",
                "Variant SKU","Variant Price","Variant Compare At Price",
                "Variant Requires Shipping","Variant Taxable",
                "Image Src","Image Position","SEO Title","Language",
                "Publisher","ISBN","Pages","Status","Product URL"
            ])

def append_csv(row):
    with open(CSV_FILE, "a", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerow(row)

# ---------------- REQUEST ----------------
def safe_get(url, session):
    for _ in range(5):
        try:
            r = session.get(url, headers=HEADERS, timeout=20)
            if r.status_code == 200:
                return r
        except:
            time.sleep(2)
    return None

# ---------------- EXTRACT ----------------
def extract_book(soup):
    title = author = price = isbn = pages = img = desc = ""

    h4 = soup.find("h4")
    if h4:
        text = h4.get_text(" ", strip=True)
        if " by " in text:
            t, a = text.split(" by ", 1)
            title, author = t.strip(), a.strip()
        else:
            title = text

    p = soup.select_one(".b-price")
    if p:
        price = re.sub(r"[^\d.]", "", p.get_text())

    img_tag = soup.select_one(".bb-item img")
    if img_tag:
        src = img_tag.get("src", "")
        img = src if src.startswith("http") else BASE_URL + "/" + src.lstrip("/")

    for li in soup.select(".newList li"):
        t = li.get_text(" ", strip=True)
        if "ISBN" in t:
            isbn = t.split(":")[-1].strip()
        if "Pages" in t:
            pages = re.sub(r"[^\d]", "", t)

    d = soup.select_one("#pane1")
    if d:
        desc = re.sub(r"\s+", " ", d.get_text(" ", strip=True))

    return title, author, price, isbn, pages, img, desc

# ---------------- MAIN ----------------
print("="*100)
print("🚀 FINAL ALL-BOOK SCRAPER STARTED")
print("="*100)

create_csv()

session = requests.Session()
queue = [START_URL]

processed = saved = 0

while queue:

    url = queue.pop(0)

    if url in visited_pages:
        continue

    visited_pages.add(url)

    res = safe_get(url, session)
    if not res:
        continue

    soup = BeautifulSoup(res.text, "html.parser")

    # ---------------- FIND BOOK LINKS ----------------
    for a in soup.find_all("a", href=True):
        href = a["href"]

        full = href if href.startswith("http") else BASE_URL + "/" + href.lstrip("/")

        # BOOK PAGE
        if "book-details" in full:
            if full in visited_books:
                continue

            visited_books.add(full)

            html = safe_get(full, session)
            if not html:
                continue

            psoup = BeautifulSoup(html.text, "html.parser")

            title, author, compare_price, isbn, pages, img, desc = extract_book(psoup)

            try:
                price = round(float(compare_price) * 0.75, 2)
            except:
                price = compare_price

            handle = full.split("/")[-2]

            row = [
                handle, title, author, desc,
                "Mehta Publishing House",
                "Media > Books > Print Books",
                "Books","", "TRUE",
                "Book cover type","Paperback",
                f"MEHTA-{handle.upper()}",
                price, compare_price,
                "true","true",
                img,1,title,"Marathi",
                "Mehta Publishing House",
                isbn,pages,"active",full
            ]

            append_csv(row)

            saved += 1
            print(f"\r📦 Books Saved: {saved}", end="")

        # ---------------- FOLLOW INTERNAL LINKS ----------------
        else:
            if BASE_URL in full and full not in visited_pages:
                queue.append(full)

    time.sleep(0.2)

print("\n")
print("="*100)
print(f"✅ DONE — {saved} TOTAL BOOKS SCRAPED")
print("="*100)