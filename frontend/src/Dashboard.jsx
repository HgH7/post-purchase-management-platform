import { useEffect, useState } from "react";
import { getReportSummary } from "./api/reports.js";

const metrics = [
  ["total_orders", "Total orders", "orders"],
  ["pending_returns", "Pending returns", "awaiting review"],
  ["total_refunds", "Total refunds", "refund records"],
  ["open_support_tickets", "Open support tickets", "need attention"],
];

export default function Dashboard({ token, onNavigate, onSignOut }) {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    getReportSummary(token)
      .then((data) => { if (active) setSummary(data); })
      .catch((reason) => { if (active) setError(reason.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token]);

  return (
    <main className="orders-page">
      <header className="order-topbar">
        <div><p className="eyebrow">Merchant workspace</p><h1>eng moonir</h1></div>
        <div className="merchant-actions">
          <button className="secondary" onClick={() => onNavigate("orders")}>Orders</button>
          <button className="secondary" onClick={() => onNavigate("reports")}>Reports</button>
          <button className="secondary" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      {error && <p className="message error" role="alert">Could not load dashboard: {error}</p>}
      {loading && <section className="order-panel" role="status">Loading your dashboard…</section>}
      {!loading && !error && summary && (
        <>
          {Object.values(summary).every((value) => value === 0) && (
            <p className="muted" role="status">No activity yet. Your summary will update as you manage orders and requests.</p>
          )}
          <section className="dashboard-grid" aria-label="Merchant operation summary">
            {metrics.map(([key, label, detail]) => (
              <article className="order-panel metric-card" key={key}>
                <span className="metric-label">{label}</span>
                <strong className="metric-value">{summary[key].toLocaleString()}</strong>
                <span className="muted">{detail}</span>
              </article>
            ))}
          </section>
          <section className="order-panel dashboard-intro">
            <h2>Keep post-purchase work moving</h2>
            <p className="muted">Review fulfillment, resolve return requests, record refunds, and respond to customer questions.</p>
            <div className="merchant-actions">
              <button className="primary-button" onClick={() => onNavigate("returns")}>Review returns</button>
              <button className="secondary" onClick={() => onNavigate("support")}>Open support</button>
            </div>
          </section>
        </>
      )}
    </main>
  );
}
