import { useEffect, useState } from "react";
import { getOrderReport, getRefundReport, getReturnReport } from "./api/reports.js";

function BarList({ title, items, labelKey = "status", valueKey = "count" }) {
  const max = Math.max(1, ...items.map((item) => item[valueKey]));
  return (
    <section className="order-panel report-panel">
      <h2>{title}</h2>
      {!items.length ? <p className="muted">No data for this date range.</p> : (
        <ul className="bar-list">
          {items.map((item) => (
            <li key={item[labelKey]}>
              <div className="bar-heading"><span>{item[labelKey]}</span><strong>{item[valueKey].toLocaleString()}</strong></div>
              <div className="bar-track"><span style={{ width: `${Math.max(3, item[valueKey] / max * 100)}%` }} /></div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function Reports({ token, onNavigate, onSignOut }) {
  const [range, setRange] = useState({ date_from: "", date_to: "" });
  const [draft, setDraft] = useState(range);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    Promise.all([
      getOrderReport(token, range), getReturnReport(token, range), getRefundReport(token, range),
    ]).then(([orders, returns, refunds]) => {
      if (active) setData({ orders, returns, refunds });
    }).catch((reason) => {
      if (active) { setError(reason.message); setData(null); }
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token, range]);

  function applyRange(event) {
    event.preventDefault();
    setRange(draft);
  }

  return (
    <main className="orders-page">
      <header className="order-topbar">
        <div><p className="eyebrow">Merchant workspace</p><h1>Analytics &amp; reports</h1></div>
        <div className="merchant-actions">
          <button className="secondary" onClick={() => onNavigate("dashboard")}>Dashboard</button>
          <button className="secondary" onClick={() => onNavigate("orders")}>Orders</button>
          <button className="secondary" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      <form className="order-panel report-filters" onSubmit={applyRange}>
        <label>From<input type="date" value={draft.date_from} onChange={(event) => setDraft({ ...draft, date_from: event.target.value })} /></label>
        <label>To<input type="date" value={draft.date_to} onChange={(event) => setDraft({ ...draft, date_to: event.target.value })} /></label>
        <button className="primary-button" type="submit">Apply dates</button>
        <button className="secondary" type="button" onClick={() => { setDraft({ date_from: "", date_to: "" }); setRange({ date_from: "", date_to: "" }); }}>Clear</button>
      </form>
      {error && <p className="message error" role="alert">Could not load reports: {error}</p>}
      {loading && <section className="order-panel" role="status">Loading reports…</section>}
      {!loading && !error && data && (
        <>
          <section className="dashboard-grid report-totals">
            <article className="order-panel metric-card"><span className="metric-label">Orders</span><strong className="metric-value">{data.orders.total_orders.toLocaleString()}</strong><span className="muted">Sales {data.orders.sales_by_currency.length ? data.orders.sales_by_currency.map((entry) => `${entry.total} ${entry.currency}`).join(" · ") : "—"}</span></article>
            <article className="order-panel metric-card"><span className="metric-label">Returns</span><strong className="metric-value">{data.returns.total_returns.toLocaleString()}</strong><span className="muted">Requests in range</span></article>
            <article className="order-panel metric-card"><span className="metric-label">Refunds</span><strong className="metric-value">{data.refunds.total_refunds.toLocaleString()}</strong><span className="muted">Amount {data.refunds.amount_by_currency.length ? data.refunds.amount_by_currency.map((entry) => `${entry.total} ${entry.currency}`).join(" · ") : "—"}</span></article>
          </section>
          {!data.orders.total_orders && !data.returns.total_returns && !data.refunds.total_refunds && <p className="muted" role="status">No report data for this date range. Try a wider range or clear the dates.</p>}
          <div className="reports-grid">
            <BarList title="Orders by status" items={data.orders.by_status} />
            <BarList title="Returns by status" items={data.returns.by_status} />
            <BarList title="Returns by reason" items={data.returns.by_reason} labelKey="reason" />
            <BarList title="Refunds by status" items={data.refunds.by_status} />
          </div>
        </>
      )}
    </main>
  );
}
