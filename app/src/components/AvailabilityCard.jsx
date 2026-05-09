export default function AvailabilityCard({ platform }) {
  const { availability } = platform;

  if (!availability || availability.total === 0)
    return (
      <div className="avail-card">
        <h3>{platform.platform}</h3>
        <p className="empty">No availability data.</p>
      </div>
    );

  return (
    <div className="avail-card">
      <h3>{platform.platform}</h3>
      <p className="avail-summary">
        Live in <strong>{availability.live}</strong> of <strong>{availability.total}</strong> pincodes
      </p>
      {availability.out_of_stock_pincodes.length > 0 && (
        <div className="oos">
          <p>Out of stock:</p>
          <ul>
            {availability.out_of_stock_pincodes.map((pin) => (
              <li key={pin}>{pin}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}