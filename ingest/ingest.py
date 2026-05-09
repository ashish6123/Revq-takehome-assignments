import json
import sqlite3
import os
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "revq.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db(conn):
    schema_path = Path(__file__).parent.parent / "schema.sql"
    with open(schema_path) as f:
        conn.executescript(f.read())

def normalize_weight_to_g(weight, unit):
    weight = float(weight)
    if unit == "kg":
        return weight * 1000
    return weight  # already grams

def get_or_create_canonical(conn, brand, canonical_name, weight_g, pack_count, category=None):
    cur = conn.execute(
        "SELECT id FROM canonical_products WHERE brand=? AND canonical_name=? AND weight_g=? AND pack_count=?",
        (brand, canonical_name, weight_g, pack_count)
    )
    row = cur.fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO canonical_products(brand, canonical_name, weight_g, pack_count, category) VALUES (?,?,?,?,?)",
        (brand, canonical_name, weight_g, pack_count, category)
    )
    return cur.lastrowid

def get_or_create_listing(conn, canonical_id, platform, platform_product_id, display_name, image_url):
    cur = conn.execute(
        "SELECT id FROM platform_listings WHERE platform=? AND platform_product_id=?",
        (platform, platform_product_id)
    )
    row = cur.fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO platform_listings(canonical_id, platform, platform_product_id, display_name, image_url) VALUES (?,?,?,?,?)",
        (canonical_id, platform, platform_product_id, display_name, image_url)
    )
    return cur.lastrowid

def ingest_blinkit(conn, data):
    scraped_at = 1714291800  # same snapshot day as others
    platform = "blinkit"
    brand = "Yogabar"

    for p in data["products"]:
        # parse pack count and weight from name
        name = p["name"]
        weight_g = p["mrp"] / 100 * 60 if "60" in name else None  # fallback
        pack_count = 1

        # better: extract from name string
        import re
        pack_match = re.search(r'Pack of (\d+)', name, re.IGNORECASE)
        if pack_match:
            pack_count = int(pack_match.group(1))
        x_match = re.search(r'(\d+)\s*x\s*\d+g', name, re.IGNORECASE)
        if x_match:
            pack_count = int(x_match.group(1))

        weight_match = re.search(r'\((\d+)\s*g\)', name, re.IGNORECASE)
        if weight_match:
            weight_g = float(weight_match.group(1))
        kg_match = re.search(r'\((\d+)\s*kg\)', name, re.IGNORECASE)
        if kg_match:
            weight_g = float(kg_match.group(1)) * 1000

        # derive canonical name: strip brand, weight, pack info
        canonical_name = re.sub(r'Yogabar\s*', '', name, flags=re.IGNORECASE)
        canonical_name = re.sub(r'\s*[\(\-]\s*(Pack of \d+|[\d\.]+\s*(kg|g)|\d+\s*x\s*\d+g)[^\)]*\)?', '', canonical_name, flags=re.IGNORECASE)
        canonical_name = canonical_name.strip(" -")

        canonical_id = get_or_create_canonical(conn, brand, canonical_name, weight_g or 0, pack_count, p.get("category"))
        listing_id = get_or_create_listing(conn, canonical_id, platform, p["blinkit_id"], p["name"], p.get("image_url"))

        conn.execute(
            "INSERT INTO price_snapshots(listing_id, scraped_at, mrp, selling_price) VALUES (?,?,?,?)",
            (listing_id, scraped_at, p["mrp"], p["selling_price"])
        )

        for av in p["availability"]:
            in_stock = 1 if av["in_stock"] else 0
            conn.execute(
                "INSERT INTO availability_snapshots(listing_id, scraped_at, pincode, in_stock) VALUES (?,?,?,?)",
                (listing_id, scraped_at, av["pincode"], in_stock)
            )

def ingest_zepto(conn, data):
    scraped_at = 1714291800
    platform = "zepto"
    brand = "Yogabar"
    import re

    for p in data["items"]:
        name = p["title"]
        pack_count = 1
        weight_g = None

        pack_match = re.search(r'PACK OF (\d+)', name, re.IGNORECASE)
        if pack_match:
            pack_count = int(pack_match.group(1))

        weight_match = re.search(r'(\d+)\s*GM', name, re.IGNORECASE)
        if weight_match:
            weight_g = float(weight_match.group(1))
        kg_match = re.search(r'(\d+)\s*KG', name, re.IGNORECASE)
        if kg_match:
            weight_g = float(kg_match.group(1)) * 1000

        canonical_name = re.sub(r'YOGABAR\s*', '', name, flags=re.IGNORECASE)
        canonical_name = re.sub(r'\s*(PACK OF \d+|\d+GM|\d+KG|[-–]\s*\d+X\d+GM)', '', canonical_name, flags=re.IGNORECASE)
        canonical_name = canonical_name.strip(" -–").title()

        category = " > ".join(p.get("category_path", []))
        canonical_id = get_or_create_canonical(conn, brand, canonical_name, weight_g or 0, pack_count, category)
        listing_id = get_or_create_listing(conn, canonical_id, platform, p["sku_code"], p["title"], p.get("image"))

        conn.execute(
            "INSERT INTO price_snapshots(listing_id, scraped_at, mrp, selling_price) VALUES (?,?,?,?)",
            (listing_id, scraped_at, p["price"]["mrp"], p["price"]["final"])
        )

        for pincode, status in p["stock_by_pincode"].items():
            in_stock = 1 if status == "available" else 0
            conn.execute(
                "INSERT INTO availability_snapshots(listing_id, scraped_at, pincode, in_stock) VALUES (?,?,?,?)",
                (listing_id, scraped_at, pincode, in_stock)
            )

def ingest_instamart(conn, data):
    scraped_at = int(data["snapshot_time"])
    platform = "instamart"
    brand = "Yogabar"
    import re

    for p in data["results"]:
        name = p["display_name"]
        weight_g = normalize_weight_to_g(p["weight"], p["weight_unit"])

        pack_count = 1
        pack_match = re.search(r'Pack of (\d+)', name, re.IGNORECASE)
        if pack_match:
            pack_count = int(pack_match.group(1))

        canonical_name = re.sub(r'Yogabar\s*', '', name, flags=re.IGNORECASE)
        canonical_name = re.sub(r'\s*\|\s*(Pack of \d+|\d+[\s]?g|\d+[\s]?kg)', '', canonical_name, flags=re.IGNORECASE)
        canonical_name = canonical_name.strip(" |")

        category = None
        canonical_id = get_or_create_canonical(conn, brand, canonical_name, weight_g, pack_count, category)
        listing_id = get_or_create_listing(conn, canonical_id, platform, p["product_id"], p["display_name"], p.get("image"))

        conn.execute(
            "INSERT INTO price_snapshots(listing_id, scraped_at, mrp, selling_price) VALUES (?,?,?,?)",
            (listing_id, scraped_at, p["store_mrp"], p["store_selling_price"])
        )

        for av in p["store_availability"]:
            in_stock = 1 if av["available_qty"] > 0 else 0
            conn.execute(
                "INSERT INTO availability_snapshots(listing_id, scraped_at, pincode, in_stock) VALUES (?,?,?,?)",
                (listing_id, scraped_at, av["pin"], in_stock)
            )

def main():
    data_dir = Path(__file__).parent / "data"
    conn = get_db()
    init_db(conn)

    with open(data_dir / "blinkit_sample.json") as f:
        ingest_blinkit(conn, json.load(f))
    print("Blinkit done")

    with open(data_dir / "zepto_sample.json") as f:
        ingest_zepto(conn, json.load(f))
    print("Zepto done")

    with open(data_dir / "instamart_sample.json") as f:
        ingest_instamart(conn, json.load(f))
    print("Instamart done")

    conn.commit()
    conn.close()
    print(f"DB written to {DB_PATH}")

if __name__ == "__main__":
    main()