-- Canonical product: platform-agnostic identity
CREATE TABLE canonical_products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    canonical_name TEXT NOT NULL,  -- e.g. "Protein Bar | Chocolate Chunk & Nuts"
    weight_g REAL NOT NULL,        -- always in grams, normalized
    pack_count INTEGER NOT NULL DEFAULT 1,
    category TEXT,
    UNIQUE(brand, canonical_name, weight_g, pack_count)
);

-- One row per product per platform
CREATE TABLE platform_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_id INTEGER NOT NULL REFERENCES canonical_products(id),
    platform TEXT NOT NULL CHECK(platform IN ('blinkit','zepto','instamart')),
    platform_product_id TEXT NOT NULL,
    display_name TEXT NOT NULL,
    image_url TEXT,
    UNIQUE(platform, platform_product_id)
);

-- Time-series prices
CREATE TABLE price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES platform_listings(id),
    scraped_at INTEGER NOT NULL,   -- unix timestamp
    mrp REAL NOT NULL,
    selling_price REAL NOT NULL
);

-- Time-series availability
CREATE TABLE availability_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL REFERENCES platform_listings(id),
    scraped_at INTEGER NOT NULL,
    pincode TEXT NOT NULL,
    in_stock INTEGER NOT NULL CHECK(in_stock IN (0,1))
);

-- Indexes
CREATE INDEX idx_price_listing_time ON price_snapshots(listing_id, scraped_at DESC);
CREATE INDEX idx_avail_listing_time ON availability_snapshots(listing_id, scraped_at DESC);
CREATE INDEX idx_avail_pincode ON availability_snapshots(pincode);