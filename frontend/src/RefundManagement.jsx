import { useEffect, useRef, useState } from "react";
import { listOrders } from "./api/orders.js";
import { listReturns } from "./api/returns.js";
import { createRefund, getRefund, listRefunds, updateRefundStatus } from "./api/refunds.js";

const statuses = ["requested", "approved", "rejected", "recorded"];
const pageSize = 10;

function Pagination({ page, total, onChange }) {
  return (
    <nav className="pagination" aria-label="Refund pages">
      <button type="button" className="secondary" disabled={page === 1} onClick={() => onChange(page - 1)}>Previous</button>
      <span>Page {page}</span>
      <button type="button" className="secondary" disabled={page * pageSize >= total} onClick={() => onChange(page + 1)}>Next</button>
    </nav>
  );
}

function RefundForm({ token, onCreated }) {
  const [orders, setOrders] = useState(null);
  const [orderPage, setOrderPage] = useState(1);
  const [returns, setReturns] = useState([]);
  const [returnsLoading, setReturnsLoading] = useState(false);
  const [returnError, setReturnError] = useState("");
  const [orderError, setOrderError] = useState("");
  const [orderId, setOrderId] = useState("");
  const [returnId, setReturnId] = useState("");
  const [amount, setAmount] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setOrders(null);
    listOrders(token, { page: orderPage, page_size: pageSize })
      .then((result) => { if (active) setOrders(result); })
      .catch((reason) => { if (active) setOrderError(reason.message); });
    return () => { active = false; };
  }, [token, orderPage]);

  useEffect(() => {
    if (!orderId) {
      setReturns([]);
      return undefined;
    }
    let active = true;
    setReturnsLoading(true);
    setReturnError("");
    listReturns(token, { page: 1, page_size: 100, order_id: orderId })
      .then((result) => { if (active) setReturns(result.items); })
      .catch((reason) => { if (active) setReturnError(reason.message); })
      .finally(() => { if (active) setReturnsLoading(false); });
    return () => { active = false; };
  }, [token, orderId]);

  const selectedOrder = orders?.items.find((order) => order.id === orderId);

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const refund = await createRefund(token, {
        order_id: orderId,
        return_id: returnId || null,
        amount,
        currency: selectedOrder.currency,
      });
      setAmount("");
      setReturnId("");
      onCreated(refund);
    } catch (reason) {
      setError(reason.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="order-panel">
      <h2>Record a refund request</h2>
      <p className="muted">This records a refund decision. It does not send money.</p>
      {orderError && <p className="error" role="alert">{orderError}</p>}
      <form className="order-form request-form" onSubmit={submit}>
        <label>
          Order
          <select value={orderId} onChange={(event) => { setOrderId(event.target.value); setReturnId(""); }} disabled={!orders?.items.length || saving} required>
            <option value="">{orders ? (orders.total ? "Select an order" : "No orders available") : (orderError ? "Orders unavailable" : "Loading orders…")}</option>
            {orders?.items.map((order) => <option key={order.id} value={order.id}>{order.external_order_number} · {order.customer_name}</option>)}
          </select>
        </label>
        {orders?.total > pageSize && (
          <Pagination
            page={orderPage}
            total={orders.total}
            onChange={(nextPage) => { setOrderId(""); setReturnId(""); setOrderPage(nextPage); }}
          />
        )}
        <label>
          Return or exchange (optional)
          <select value={returnId} onChange={(event) => setReturnId(event.target.value)} disabled={!selectedOrder || saving}>
            <option value="">{returnsLoading ? "Loading return requests…" : "No linked return request"}</option>
            {returns.map((request) => (
              <option key={request.id} value={request.id}>{request.request_type} · {request.status} · {request.reason}</option>
            ))}
          </select>
        </label>
        {returnError && <p className="error" role="alert">{returnError}</p>}
        <div className="form-row">
          <label>Amount<input type="number" min="0.01" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} required disabled={!selectedOrder || saving} /></label>
          <label>Currency<input value={selectedOrder?.currency || ""} readOnly placeholder="Select an order" /></label>
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary-button" type="submit" disabled={saving || !orderId || !amount}>
          {saving ? "Saving…" : "Create refund request"}
        </button>
      </form>
    </section>
  );
}

function RefundDetails({ token, refundId, onUpdated }) {
  const heading = useRef(null);
  const [refund, setRefund] = useState(null);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    heading.current?.focus();
    let active = true;
    getRefund(token, refundId)
      .then((result) => {
        if (!active) return;
        setRefund(result);
        setStatus(result.status);
      })
      .catch((reason) => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [token, refundId]);

  async function saveStatus(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const updated = await updateRefundStatus(token, refundId, status);
      setRefund(updated);
      setStatus(updated.status);
      onUpdated();
    } catch (reason) {
      setError(reason.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="order-panel request-details">
      <h2 ref={heading} tabIndex={-1}>Refund details</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {!refund && !error && <p role="status">Loading refund…</p>}
      {refund && (
        <>
          <dl>
            <dt>Order</dt><dd>{refund.order_number}</dd>
            <dt>Amount</dt><dd>{refund.amount} {refund.currency}</dd>
            <dt>Return request</dt><dd>{refund.return_id ? "Linked" : "None"}</dd>
            <dt>Requested</dt><dd>{new Date(refund.requested_at).toLocaleString()}</dd>
            <dt>Record ID</dt><dd><code>{refund.id}</code></dd>
          </dl>
          <form className="order-form" onSubmit={saveStatus}>
            <label>
              Refund status
              <select value={status} onChange={(event) => setStatus(event.target.value)} disabled={saving}>
                {statuses.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
            <button className="primary-button" type="submit" disabled={saving || status === refund.status}>
              {saving ? "Saving…" : "Update status"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}

function RefundManagement({ token, onSignOut, onOrders, onReturns, onDashboard }) {
  const [list, setList] = useState(null);
  const [page, setPage] = useState(1);
  const [filter, setFilter] = useState("");
  const [selectedId, setSelectedId] = useState(null);
  const [version, setVersion] = useState(0);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    setList(null);
    setError("");
    listRefunds(token, { page, page_size: pageSize, status: filter })
      .then((result) => { if (active) setList(result); })
      .catch((reason) => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [token, page, filter, version]);

  function onCreated(refund) {
    setSelectedId(refund.id);
    setFilter("");
    setPage(1);
    setVersion((current) => current + 1);
    setNotice("Refund request recorded.");
  }

  function onUpdated() {
    setPage(1);
    setVersion((current) => current + 1);
    setNotice("Refund status updated.");
  }

  return (
    <main className="orders-page">
      <header className="order-topbar">
        <div><p className="eyebrow">Merchant workspace</p><h1>kyt7tyfrt</h1></div>
        <div className="merchant-actions">
          <button className="secondary" onClick={onDashboard}>Dashboard</button>
          <button className="secondary" onClick={onOrders}>Orders</button>
          <button className="secondary" onClick={onReturns}>Returns &amp; exchanges</button>
          <button className="secondary" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="order-layout">
        <div className="request-sidebar">
          <RefundForm token={token} onCreated={onCreated} />
          {selectedId && <RefundDetails key={selectedId} token={token} refundId={selectedId} onUpdated={onUpdated} />}
        </div>
        <section className="order-panel">
          <div className="section-heading"><h2>Refund records</h2>{list && <span>{list.total} total</span>}</div>
          <div className="filters">
            <label>
              Filter by status
              <select value={filter} onChange={(event) => { setFilter(event.target.value); setPage(1); }}>
                <option value="">All statuses</option>
                {statuses.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </label>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {!list && !error && <p role="status">Loading refunds…</p>}
          {list && (
            <>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Order</th><th>Amount</th><th>Requested</th><th>Status</th><th>Details</th></tr></thead>
                  <tbody>
                    {list.items.map((refund) => (
                      <tr key={refund.id}>
                        <td>{refund.order_number}</td>
                        <td>{refund.amount} {refund.currency}</td>
                        <td>{new Date(refund.requested_at).toLocaleDateString()}</td>
                        <td><span className="status">{refund.status}</span></td>
                        <td><button className="text-button" onClick={() => setSelectedId(refund.id)}>View</button></td>
                      </tr>
                    ))}
                    {!list.items.length && <tr><td colSpan={5} className="empty">No refund records match this filter.</td></tr>}
                  </tbody>
                </table>
              </div>
              {list.total > pageSize && <Pagination page={page} total={list.total} onChange={setPage} />}
            </>
          )}
        </section>
      </div>
    </main>
  );
}

export default RefundManagement;
