import express from "express";
import cors from "cors";
import Database from "better-sqlite3";
import path from "path";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
app.use(cors());
app.use(express.json());

const DB_PATH = path.join(__dirname, "..", "revq.db");
const db = new Database(DB_PATH);

// GET /api/products — list all canonical products
app.get("/api/products", (req, res) => {
  const products = db.prepare(`
    SELECT id, brand, canonical_name, weight_g, pack_count, category
    FROM canonical_products
    ORDER BY category, canonical_name
  `).all();
  res.json(products);
});

// GET /api/product/:id — full detail for one canonical product
app.get("/api/product/:id", (req, res) => {
  const { id } = req.params;

  const product = db.prepare(`
    SELECT id, brand, canonical_name, weight_g, pack_count, category
    FROM canonical_products WHERE id = ?
  `).get(id);

  if (!product) return res.status(404).json({ error: "Product not found" });

  const listings = db.prepare(`
    SELECT id, platform, platform_product_id, display_name, image_url
    FROM platform_listings WHERE canonical_id = ?
  `).all(id);

  const result = {
    ...product,
    platforms: listings.map((listing) => {
      const price = db.prepare(`
        SELECT mrp, selling_price, scraped_at
        FROM price_snapshots
        WHERE listing_id = ?
        ORDER BY scraped_at DESC LIMIT 1
      `).get(listing.id);

      const availability = db.prepare(`
        SELECT pincode, in_stock, scraped_at
        FROM availability_snapshots
        WHERE listing_id = ?
        ORDER BY scraped_at DESC
      `).all(listing.id);

      // get only latest snapshot per pincode
      const latestByPincode = {};
      for (const row of availability) {
        if (!latestByPincode[row.pincode]) {
          latestByPincode[row.pincode] = row;
        }
      }
      const availabilityList = Object.values(latestByPincode);
      const liveCount = availabilityList.filter(a => a.in_stock).length;
      const totalCount = availabilityList.length;
      const outOfStock = availabilityList.filter(a => !a.in_stock).map(a => a.pincode);

      return {
        platform: listing.platform,
        display_name: listing.display_name,
        image_url: listing.image_url,
        price,
        availability: {
          live: liveCount,
          total: totalCount,
          out_of_stock_pincodes: outOfStock,
        },
        last_scraped: price?.scraped_at ?? null,
      };
    }),
  };

  res.json(result);
});

const PORT = 3001;
app.listen(PORT, () => console.log(`API running on http://localhost:${PORT}`));