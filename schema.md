# Schema Design Notes

## 1. Cross-platform product identity

A "product" in our schema is modeled at two levels:
- `canonical_products` — the platform-agnostic identity, keyed on (brand, canonical_name, weight_g, pack_count)
- `platform_listings` — one row per product per platform, holding the platform's own ID and display name

Matching logic: normalize weight to grams (Instamart sometimes uses kg), extract pack count from the name, match on flavor/variant + weight + pack count.

**What this breaks on:**
- Ambiguous names: Blinkit "21g Protein Bar Double Cocoa" vs Zepto "20G Protein Bar Double Cocoa" — treated as the same canonical product (judgment call: same MRP ₹720, same pack of 6, close enough).
- Blinkit-only products (Dark Chocolate PB, Almond Fudge Pack of 12) have no cross-platform match — they get a canonical entry but only one listing.
- If a brand renames a product on one platform, the match breaks silently.

## 2. Denormalization / index for scale

Added `idx_price_listing_time ON price_snapshots(listing_id, scraped_at DESC)`.

The most common query is "latest price for listing X" — this index makes it a single B-tree seek instead of a full scan. Same pattern for availability.

## 3. What changes at 100× scrape volume

- Move price_snapshots and availability_snapshots to a time-series DB (TimescaleDB or ClickHouse) — SQLite will choke on append-heavy workloads at scale.
- Partition availability_snapshots by platform + date.
- Add a `latest_prices` materialized view so the product detail screen doesn't recompute MAX(scraped_at) every request.