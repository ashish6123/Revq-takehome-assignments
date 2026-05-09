import { useState, useEffect } from "react";
import PriceTable from "./PriceTable";
import AvailabilityCard from "./AvailabilityCard";

export default function ProductDetail({ id }) {
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    setProduct(null);
    fetch(`http://localhost:3001/api/product/${id}`)
      .then((r) => {
        if (!r.ok) throw new Error("Failed to fetch product");
        return r.json();
      })
      .then((data) => {
        setProduct(data);
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, [id]);

  if (loading) return <div className="state">Loading product...</div>;
  if (error) return <div className="state error">Error: {error}</div>;
  if (!product) return <div className="state">No data.</div>;

  const image = product.platforms.find((p) => p.image_url)?.image_url;

  return (
    <div className="product-detail">
      <div className="product-header">
        {image && <img src={image} alt={product.canonical_name} onError={(e) => e.target.style.display="none"} />}
        <div>
          <h1>{product.canonical_name}</h1>
          <p className="meta">{product.brand} · {product.weight_g}g · Pack of {product.pack_count}</p>
          {product.category && <p className="meta">{product.category}</p>}
        </div>
      </div>
      <h2>Price Comparison</h2>
      <PriceTable platforms={product.platforms} />
      <h2>Availability</h2>
      <div className="availability-grid">
        {product.platforms.map((p) => (
          <AvailabilityCard key={p.platform} platform={p} />
        ))}
      </div>
    </div>
  );
}