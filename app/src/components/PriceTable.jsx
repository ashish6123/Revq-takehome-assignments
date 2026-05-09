export default function PriceTable({ platforms }) {
  if (!platforms || platforms.length === 0)
    return <p className="empty">No platform data available.</p>;

  return (
    <table className="price-table">
      <thead>
        <tr>
          <th>Platform</th>
          <th>MRP (₹)</th>
          <th>Price (₹)</th>
          <th>Discount</th>
          <th>Last Scraped</th>
        </tr>
      </thead>
      <tbody>
        {platforms.map((p) => {
          const discount = p.price
            ? Math.round(((p.price.mrp - p.price.selling_price) / p.price.mrp) * 100)
            : null;
          const scraped = p.last_scraped
            ? new Date(p.last_scraped * 1000).toLocaleDateString("en-IN")
            : "—";
          return (
            <tr key={p.platform}>
              <td className="platform-name">{p.platform}</td>
              <td>{p.price ? `₹${p.price.mrp}` : "—"}</td>
              <td>{p.price ? `₹${p.price.selling_price}` : "—"}</td>
              <td>{discount !== null ? `${discount}%` : "—"}</td>
              <td>{scraped}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}