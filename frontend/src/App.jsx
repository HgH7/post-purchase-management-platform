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

async function readResponse(response) {
  const result = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(result.detail || "The request could not be completed.");
  }
  return result;
}

function App() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [loginError, setLoginError] = useState("");
  const [merchants, setMerchants] = useState([]);
  const [listOffset, setListOffset] = useState(0);
  const [canGoNext, setCanGoNext] = useState(false);
  const [selectedId, setSelectedId] = useState("");
  const [selectedMerchant, setSelectedMerchant] = useState(null);
  const [newName, setNewName] = useState("");
  const [editName, setEditName] = useState("");
  const [pageError, setPageError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    if (!token) return undefined;

    const controller = new AbortController();
    setLoading(true);
    fetch(`${apiBaseUrl}/api/v1/merchants?offset=${listOffset}&limit=50`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(readResponse)
      .then((result) => {
        setMerchants(result);
        setCanGoNext(result.length === 50);
        setPageError("");
        if (result.length > 0 && !result.some((merchant) => merchant.id === selectedId)) {
          setSelectedId(result[0].id);
        }
        if (result.length === 0) {
          setSelectedId("");
          setSelectedMerchant(null);
        }
      })
      .catch((error) => {
        if (error.name !== "AbortError") setPageError(error.message);
      })
      .finally(() => setLoading(false));

    return () => controller.abort();
  }, [token, refreshKey, listOffset]);

  useEffect(() => {
    if (!token || !selectedId) return undefined;

    const controller = new AbortController();
    fetch(`${apiBaseUrl}/api/v1/merchants/${selectedId}`, {
      headers: { Authorization: `Bearer ${token}` },
      signal: controller.signal,
    })
      .then(readResponse)
      .then((merchant) => {
        setSelectedMerchant(merchant);
        setEditName(merchant.name);
      })
      .catch((error) => {
        if (error.name !== "AbortError") setPageError(error.message);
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

    return () => controller.abort();
  }, [token, selectedId, refreshKey]);

  async function handleLogin(event) {
    event.preventDefault();
    setLoginError("");
    try {
      const loginResponse = await fetch(`${apiBaseUrl}/api/v1/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ username: email, password }),
      });
      const loginResult = await readResponse(loginResponse);
      const profileResponse = await fetch(`${apiBaseUrl}/api/v1/auth/me`, {
        headers: { Authorization: `Bearer ${loginResult.access_token}` },
      });
      const profile = await readResponse(profileResponse);
      if (profile.role !== "platform_admin") {
        setLoginError("This page is available to Platform Admin users only.");
        return;
      }
      setToken(loginResult.access_token);
      setPassword("");
    } catch (error) {
      setLoginError(error.message || "Unable to sign in.");
    }
  }

  async function handleCreate(event) {
    event.preventDefault();
    setPageError("");
    setNotice("");
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/merchants`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name: newName }),
      });
      const merchant = await readResponse(response);
      setNewName("");
      setListOffset(0);
      setSelectedId(merchant.id);
      setNotice("Merchant account created.");
      setRefreshKey((value) => value + 1);
    } catch (error) {
      setPageError(error.message);
    }
  }

  async function handleUpdate(event) {
    event.preventDefault();
    if (!selectedMerchant) return;
    setPageError("");
    setNotice("");
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/merchants/${selectedMerchant.id}`, {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name: editName }),
      });
      const merchant = await readResponse(response);
      setSelectedMerchant(merchant);
      setEditName(merchant.name);
      setNotice("Merchant information updated.");
      setRefreshKey((value) => value + 1);
    } catch (error) {
      setPageError(error.message);
    }
  }

  async function toggleAccountStatus() {
    if (!selectedMerchant) return;
    setPageError("");
    setNotice("");
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/merchants/${selectedMerchant.id}`, {
        method: "PATCH",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ is_active: !selectedMerchant.is_active }),
      });
      const merchant = await readResponse(response);
      setSelectedMerchant(merchant);
      setNotice(`Account ${merchant.is_active ? "activated" : "deactivated"}.`);
      setRefreshKey((value) => value + 1);
    } catch (error) {
      setPageError(error.message);
    }
  }

  if (!token) {
    return (
      <main className="login-page">
        <form className="login-card" onSubmit={handleLogin}>
          <p className="eyebrow">Platform administration</p>
          <h1>Merchant accounts</h1>
          <p className="muted">Sign in with a Platform Admin account to continue.</p>
          <label>
            Email
            <input
              type="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
            />
          </label>
          {loginError && <p className="message error" role="alert">{loginError}</p>}
          <button className="primary-button" type="submit">Sign in</button>
        </form>
      </main>
    );
  }

  return (
    <main className="admin-page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Platform administration</p>
          <h1>Merchant accounts</h1>
        </div>
        <button className="quiet-button" onClick={() => setToken("")}>Sign out</button>
      </header>

      <section className="workspace-grid">
        <div className="panel merchant-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Merchants</h2>
              <p className="muted">
                Showing {merchants.length ? listOffset + 1 : 0}–{listOffset + merchants.length} accounts
              </p>
            </div>
            <button className="quiet-button" onClick={() => setRefreshKey((value) => value + 1)}>
              Refresh
            </button>
          </div>
          {loading ? <p className="muted">Loading accounts…</p> : null}
          {!loading && merchants.length === 0 ? <p className="muted">No merchant accounts yet.</p> : null}
          <ul className="merchant-list">
            {merchants.map((merchant) => (
              <li key={merchant.id}>
                <button
                  className={`merchant-choice ${merchant.id === selectedId ? "selected" : ""}`}
                  onClick={() => setSelectedId(merchant.id)}
                >
                  <span>
                    <strong>{merchant.name}</strong>
                    <small>{merchant.is_active ? "Active" : "Deactivated"}</small>
                  </span>
                  <span aria-hidden="true">›</span>
                </button>
              </li>
            ))}
          </ul>
          <div className="pagination-row">
            <button
              className="quiet-button"
              disabled={listOffset === 0}
              onClick={() => setListOffset((value) => Math.max(0, value - 50))}
            >
              Previous
            </button>
            <button
              className="quiet-button"
              disabled={!canGoNext}
              onClick={() => setListOffset((value) => value + 50)}
            >
              Next
            </button>
          </div>
        </div>

        <div className="details-column">
          <form className="panel create-panel" onSubmit={handleCreate}>
            <h2>Create merchant</h2>
            <div className="inline-form">
              <label className="grow">
                Merchant name
                <input
                  maxLength="150"
                  value={newName}
                  onChange={(event) => setNewName(event.target.value)}
                  placeholder="Example Shop"
                  required
                />
              </label>
              <button className="primary-button" type="submit">Create account</button>
            </div>
          </form>

          <section className="panel detail-panel">
            {selectedMerchant ? (
              <>
                <div className="panel-heading">
                  <div>
                    <p className="eyebrow">Merchant details</p>
                    <h2>{selectedMerchant.name}</h2>
                  </div>
                  <span className={`status-pill ${selectedMerchant.is_active ? "active" : "inactive"}`}>
                    {selectedMerchant.is_active ? "Active" : "Deactivated"}
                  </span>
                </div>
                <form onSubmit={handleUpdate}>
                  <label>
                    Merchant name
                    <input
                      maxLength="150"
                      value={editName}
                      onChange={(event) => setEditName(event.target.value)}
                      required
                    />
                  </label>
                  <div className="detail-meta">
                    <span>Account ID</span>
                    <code>{selectedMerchant.id}</code>
                    <span>Created</span>
                    <span>{new Date(selectedMerchant.created_at).toLocaleString()}</span>
                  </div>
                  <div className="button-row">
                    <button className="primary-button" type="submit">Save changes</button>
                    <button className="quiet-button" type="button" onClick={toggleAccountStatus}>
                      {selectedMerchant.is_active ? "Deactivate account" : "Activate account"}
                    </button>
                  </div>
                </form>
              </>
            ) : (
              <div className="empty-details">
                <h2>Select a merchant</h2>
                <p className="muted">Choose an account from the list to view or update its details.</p>
              </div>
            )}
          </section>
          {pageError && <p className="message error" role="alert">{pageError}</p>}
          {notice && <p className="message success" role="status">{notice}</p>}
        </div>
      </section>
    </main>
  );
}

export default App;
