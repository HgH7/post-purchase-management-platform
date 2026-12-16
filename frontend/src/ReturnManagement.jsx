import { useEffect, useRef, useState } from "react";
import { listOrders } from "./api/orders.js";
import { createReturn, getReturn, listReturns, updateReturnStatus } from "./api/returns.js";

const statuses = {
  requested: "Requested",
  approved: "Approved",
  rejected: "Rejected",
  completed: "Completed",
};
const types = { return: "Return", exchange: "Exchange" };
const pageSize = 10;

function Pagination({ page, total, onChange, label }) {
  return (
    <nav className="pagination" aria-label={label}>
      <button type="button" className="secondary" disabled={page === 1} onClick={() => onChange(page - 1)}>Previous</button>
      <span>Page {page}</span>
      <button type="button" className="secondary" disabled={page * pageSize >= total} onClick={() => onChange(page + 1)}>Next</button>
    </nav>
  );
}

function RequestForm({ token, onCreated }) {
  const [orders, setOrders] = useState(null);
  const [page, setPage] = useState(1);
  const [orderId, setOrderId] = useState("");
  const [type, setType] = useState("return");
  const [reason, setReason] = useState("");
  const [saving, setSaving] = useState(false);
  const [orderError, setOrderError] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    listOrders(token, { page, page_size: pageSize })
      .then((result) => { if (active) setOrders(result); })
      .catch((err) => { if (active) setOrderError(err.message); });
    return () => { active = false; };
  }, [token, page]);

  function changePage(nextPage) {
    setOrderId("");
    setOrders(null);
    setOrderError("");
    setPage(nextPage);
  }

  async function submit(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const request = await createReturn(token, {
        order_id: orderId,
        request_type: type,
        reason: reason.trim(),
      });
      setOrderId("");
      setReason("");
      onCreated(request);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="order-panel">
      <h2>Create a request</h2>
      {orderError && <p className="error" role="alert">{orderError}</p>}
      <form className="order-form request-form" onSubmit={submit}>
        <label>
          Order
          <select value={orderId} onChange={(event) => setOrderId(event.target.value)} disabled={!orders?.items.length || saving} required>
            <option value="">{orders ? (orders.total ? "Select an order" : "No orders available") : (orderError ? "Orders unavailable" : "Loading orders…")}</option>
            {orders?.items.map((order) => (
              <option key={order.id} value={order.id}>{order.external_order_number} · {order.customer_name}</option>
            ))}
          </select>
        </label>
        {orders && orders.total > pageSize && (
          <Pagination page={page} total={orders.total} onChange={changePage} label="Order pages" />
        )}
        <label>
          Request type
          <select value={type} onChange={(event) => setType(event.target.value)} disabled={saving}>
            {Object.entries(types).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        <label>
          Reason
          <textarea rows={4} value={reason} onChange={(event) => setReason(event.target.value)} disabled={saving} required />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary-button" type="submit" disabled={saving || !orderId || !reason.trim()}>
          {saving ? "Creating…" : "Create request"}
        </button>
      </form>
    </section>
  );
}

function RequestDetails({ token, requestId, onUpdated }) {
  const heading = useRef(null);
  const [request, setRequest] = useState(null);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    heading.current.focus();
    let active = true;
    getReturn(token, requestId)
      .then((result) => {
        if (!active) return;
        setRequest(result);
        setStatus(result.status);
      })
      .catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [token, requestId]);

  async function saveStatus(event) {
    event.preventDefault();
    setError("");
    setSaving(true);
    try {
      const result = await updateReturnStatus(token, requestId, status);
      setRequest(result);
      setStatus(result.status);
      onUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="order-panel request-details">
      <h2 ref={heading} tabIndex={-1}>Request details</h2>
      {error && <p className="error" role="alert">{error}</p>}
      {!request && !error && <p role="status">Loading request…</p>}
      {request && (
        <>
          <dl>
            <dt>Order</dt><dd>{request.order_number}</dd>
            <dt>Type</dt><dd>{types[request.request_type]}</dd>
            <dt>Requested</dt><dd>{new Date(request.requested_at).toLocaleString()}</dd>
            <dt>Reason</dt><dd className="request-reason">{request.reason}</dd>
          </dl>
          <form className="order-form" onSubmit={saveStatus}>
            <label>
              Request status
              <select value={status} onChange={(event) => setStatus(event.target.value)} disabled={saving}>
                {!Object.hasOwn(statuses, request.status) && <option value={request.status}>{request.status}</option>}
                {Object.entries(statuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
            <button className="primary-button" type="submit" disabled={saving || status === request.status}>
              {saving ? "Saving…" : "Update status"}
            </button>
          </form>
        </>
      )}
    </section>
  );
}

export default function ReturnManagement({ token, onSignOut, onOrders, onRefunds, onDashboard }) {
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
    listReturns(token, { page, page_size: pageSize, status: filter })
      .then((result) => { if (active) setList(result); })
      .catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [token, page, filter, version]);

  function onCreated(request) {
    setSelectedId(request.id);
    setFilter("");
    setPage(1);
    setVersion((current) => current + 1);
    setNotice(`${types[request.request_type]} request created.`);
  }

  function onUpdated() {
    setPage(1);
    setVersion((current) => current + 1);
    setNotice("Request status updated.");
  }

  return (
    <main className="orders-page">
      <header className="order-topbar">
        <h1>Returns &amp; exchanges</h1>
        <div className="merchant-actions">
          <button className="secondary" onClick={onDashboard}>Dashboard</button>
          <button className="secondary" onClick={onOrders}>Orders</button>
          <button className="secondary" onClick={onRefunds}>Refunds</button>
          <button className="secondary" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="order-layout">
        <div className="request-sidebar">
          <RequestForm token={token} onCreated={onCreated} />
          {selectedId && (
            <RequestDetails key={selectedId} token={token} requestId={selectedId} onUpdated={onUpdated} />
          )}
        </div>
        <section className="order-panel">
          <div className="section-heading"><h2>Requests</h2>{list && <span>{list.total} total</span>}</div>
          <div className="filters">
            <label>
              Filter by status
              <select value={filter} onChange={(event) => { setFilter(event.target.value); setPage(1); }}>
                <option value="">All statuses</option>
                {Object.entries(statuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
              </select>
            </label>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {!list && !error && <p role="status">Loading requests…</p>}
          {list && (
            <>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Order</th><th>Type</th><th>Requested</th><th>Status</th><th>Details</th></tr></thead>
                  <tbody>
                    {list.items.map((request) => (
                      <tr key={request.id}>
                        <td>{request.order_number}</td>
                        <td>{types[request.request_type]}</td>
                        <td>{new Date(request.requested_at).toLocaleDateString()}</td>
                        <td><span className="status">{statuses[request.status] ?? request.status}</span></td>
                        <td><button className="text-button" aria-label={`View ${types[request.request_type].toLowerCase()} request for order ${request.order_number}`} onClick={() => setSelectedId(request.id)}>View</button></td>
                      </tr>
                    ))}
                    {!list.items.length && <tr><td colSpan={5} className="empty">No requests match this filter.</td></tr>}
                  </tbody>
                </table>
              </div>
              {list.total > pageSize && <Pagination page={page} total={list.total} onChange={setPage} label="Request pages" />}
            </>
          )}
        </section>
      </div>
    </main>
  );
}
