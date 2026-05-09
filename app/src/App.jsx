import { useState, useEffect } from "react";
import ProductDetail from "./components/ProductDetail";
import "./App.css";

export default function App() {
  const [products, setProducts] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch("http://localhost:3001/api/products")
      .then((r) => {
        if (!r.ok) throw new Error("Failed to fetch products");
        return r.json();
      })
      .then((data) => {
        setProducts(data);
        setLoading(false);
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, []);

  if (loading) return <div className="state">Loading products...</div>;
  if (error) return <div className="state error">Error: {error}</div>;
  if (products.length === 0) return <div className="state">No products found.</div>;

  return (
    <div className="app">
      <aside className="sidebar">
        <h2>Yogabar Products</h2>
        <ul>
          {products.map((p) => (
            <li
              key={p.id}
              className={selectedId === p.id ? "active" : ""}
              onClick={() => setSelectedId(p.id)}
            >
              {p.canonical_name}
              <span className="weight">{p.weight_g}g × {p.pack_count}</span>
            </li>
          ))}
        </ul>
      </aside>
      <main className="main">
        {selectedId
          ? <ProductDetail id={selectedId} />
          : <div className="state">← Select a product</div>
        }
      </main>
    </div>
  );
}