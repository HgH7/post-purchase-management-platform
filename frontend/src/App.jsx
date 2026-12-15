import { useEffect, useState } from "react";
import {
  createOrder,
  getCurrentUser,
  getOrder,
  listOrders,
  login,
  updateOrder,
} from "./api/orders.js";
import "./styles.css";

const emptyForm = {
  external_order_number: "",
  customer_name: "",
  customer_email: "",
  order_date: "",
  total_amount: "",
  currency: "USD",
  status: "pending",
  tracking_number: "",
};
const statuses = ["pending", "processing", "shipped", "delivered", "cancelled"];

function App() {
  const [token, setToken] = useState(() => sessionStorage.getItem("accessToken"));
  const [orders, setOrders] = useState([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState({ status: "", date_from: "", date_to: "" });
  const [form, setForm] = useState(emptyForm);
  const [editingId, setEditingId] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [ready, setReady] = useState(false);

  async function loadOrders(activeToken = token, activePage = page, activeFilters = filters) {
    const result = await listOrders(activeToken, { page: activePage, page_size: 10, ...activeFilters });
    setOrders(result.items);
    setTotal(result.total);
  }

  useEffect(() => {
    if (!token) return;
    getCurrentUser(token)
      .then((user) => {
        if (user.role !== "merchant") throw new Error("This screen is for merchant accounts.");
        return loadOrders(token);
      })
      .catch((reason) => {
        sessionStorage.removeItem("accessToken");
        setToken(null);
        setError(reason.message);
      })
      .finally(() => setReady(true));
  }, [token]);

  async function handleLogin(event) {
    event.preventDefault();
    setError("");
    try {
      const result = await login(email, password);
      const user = await getCurrentUser(result.access_token);
      if (user.role !== "merchant") throw new Error("This screen is for merchant accounts.");
      sessionStorage.setItem("accessToken", result.access_token);
      setToken(result.access_token);
      setMessage("");
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function startEdit(order) {
    setError("");
    try {
      const fullOrder = await getOrder(token, order.id);
      setEditingId(fullOrder.id);
      setForm({
        ...fullOrder,
        order_date: fullOrder.order_date.slice(0, 16),
        total_amount: String(fullOrder.total_amount),
        tracking_number: fullOrder.tracking_number || "",
      });
      setMessage("");
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function handleSave(event) {
    event.preventDefault();
    setError("");
    const payload = {
      ...form,
      order_date: new Date(form.order_date).toISOString(),
      total_amount: Number(form.total_amount),
      tracking_number: form.tracking_number || null,
    };
    try {
      if (editingId) {
        await updateOrder(token, editingId, payload);
        setMessage("Order updated.");
      } else {
        await createOrder(token, payload);
        setMessage("Order created.");
      }
      setForm(emptyForm);
      setEditingId(null);
      await loadOrders();
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function applyFilters(event) {
    event.preventDefault();
    const nextPage = 1;
    setPage(nextPage);
    try {
      await loadOrders(token, nextPage, filters);
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function changePage(nextPage) {
    setPage(nextPage);
    try {
      await loadOrders(token, nextPage);
    } catch (reason) {
      setError(reason.message);
    }
  }

  if (!token) {
    return (
      <main className="page login-page">
        <form className="card login-card" onSubmit={handleLogin}>
          <p className="eyebrow">Merchant workspace</p>
          <h1>Sign in</h1>
          <p>Use your merchant account to manage orders.</p>
          <label>Email<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></label>
          <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required /></label>
          {error && <p className="error" role="alert">{error}</p>}
          <button type="submit">Sign in</button>
        </form>
      </main>
    );
  }

  return (
    <main className="page">
      <header className="topbar">
        <div><p className="eyebrow">Merchant workspace</p><h1>Orders</h1></div>
        <button className="secondary" onClick={() => { sessionStorage.removeItem("accessToken"); setToken(null); }}>Sign out</button>
      </header>
      {message && <p className="notice" role="status">{message}</p>}
      {error && <p className="error" role="alert">{error}</p>}
      <section className="layout">
        <section className="panel">
          <h2>{editingId ? "Update order" : "Create an order"}</h2>
          <form className="order-form" onSubmit={handleSave}>
            <label>Order number<input value={form.external_order_number} onChange={(e) => setForm({ ...form, external_order_number: e.target.value })} required maxLength="100" /></label>
            <label>Customer name<input value={form.customer_name} onChange={(e) => setForm({ ...form, customer_name: e.target.value })} required maxLength="200" /></label>
            <label>Customer email<input type="email" value={form.customer_email} onChange={(e) => setForm({ ...form, customer_email: e.target.value })} required /></label>
            <label>Order date<input type="datetime-local" value={form.order_date} onChange={(e) => setForm({ ...form, order_date: e.target.value })} required /></label>
            <div className="form-row">
              <label>Total amount<input type="number" min="0" step="0.01" value={form.total_amount} onChange={(e) => setForm({ ...form, total_amount: e.target.value })} required /></label>
              <label>Currency<input value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })} minLength="3" maxLength="3" required /></label>
            </div>
            <label>Status<select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>{statuses.map((status) => <option key={status}>{status}</option>)}</select></label>
            <label>Tracking number<input value={form.tracking_number} onChange={(e) => setForm({ ...form, tracking_number: e.target.value })} maxLength="120" /></label>
            <button type="submit">{editingId ? "Save changes" : "Create order"}</button>
            {editingId && <button className="secondary" type="button" onClick={() => { setEditingId(null); setForm(emptyForm); }}>Cancel edit</button>}
          </form>
        </section>
        <section className="panel orders-panel">
          <div className="section-heading"><h2>Order list</h2><span>{total} orders</span></div>
          <form className="filters" onSubmit={applyFilters}>
            <label>Status<select value={filters.status} onChange={(e) => setFilters({ ...filters, status: e.target.value })}><option value="">All</option>{statuses.map((status) => <option key={status}>{status}</option>)}</select></label>
            <label>From<input type="date" value={filters.date_from} onChange={(e) => setFilters({ ...filters, date_from: e.target.value })} /></label>
            <label>To<input type="date" value={filters.date_to} onChange={(e) => setFilters({ ...filters, date_to: e.target.value })} /></label>
            <button type="submit">Filter</button>
          </form>
          <div className="table-wrap"><table><thead><tr><th>Order</th><th>Customer</th><th>Date</th><th>Status</th><th>Amount</th><th></th></tr></thead>
            <tbody>{orders.map((order) => <tr key={order.id}><td>{order.external_order_number}</td><td>{order.customer_name}<small>{order.customer_email}</small></td><td>{new Date(order.order_date).toLocaleDateString()}</td><td><span className="status">{order.status}</span></td><td>{order.total_amount} {order.currency}</td><td><button className="text-button" onClick={() => startEdit(order)}>View / edit</button></td></tr>)}
              {orders.length === 0 && <tr><td colSpan="6" className="empty">{ready ? "No orders match these filters." : "Loading orders…"}</td></tr>}</tbody>
          </table></div>
          <div className="pagination"><button className="secondary" disabled={page <= 1} onClick={() => changePage(page - 1)}>Previous</button><span>Page {page}</span><button className="secondary" disabled={page * 10 >= total} onClick={() => changePage(page + 1)}>Next</button></div>
        </section>
      </section>
    </main>
  );
}

export default App;
