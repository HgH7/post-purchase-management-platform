import { useEffect, useState } from "react";
import {
  createMerchant,
  getMerchant,
  listMerchants,
  updateMerchant,
} from "./api/merchants.js";

function MerchantManagement({ token, onSignOut }) {
  const [merchants, setMerchants] = useState([]);
  const [listOffset, setListOffset] = useState(0);
  const [selectedId, setSelectedId] = useState("");
  const [selectedMerchant, setSelectedMerchant] = useState(null);
  const [newName, setNewName] = useState("");
  const [editName, setEditName] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    listMerchants(token, { offset: listOffset })
      .then((result) => {
        if (!active) return;
        setMerchants(result);
        setError("");
        if (result.length && !result.some((merchant) => merchant.id === selectedId)) {
          setSelectedId(result[0].id);
        } else if (!result.length) {
          setSelectedId("");
          setSelectedMerchant(null);
        }
      })
      .catch((reason) => { if (active) setError(reason.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token, listOffset, refreshKey]);

  useEffect(() => {
    if (!selectedId) return;
    let active = true;
    getMerchant(token, selectedId)
      .then((merchant) => {
        if (!active) return;
        setSelectedMerchant(merchant);
        setEditName(merchant.name);
      })
      .catch((reason) => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [token, selectedId, refreshKey]);

  async function handleCreate(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    try {
      const merchant = await createMerchant(token, newName.trim());
      setNewName("");
      setListOffset(0);
      setSelectedId(merchant.id);
      setNotice("Merchant account created.");
      setRefreshKey((value) => value + 1);
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function handleUpdate(event) {
    event.preventDefault();
    if (!selectedMerchant) return;
    setError("");
    setNotice("");
    try {
      const merchant = await updateMerchant(token, selectedMerchant.id, { name: editName.trim() });
      setSelectedMerchant(merchant);
      setEditName(merchant.name);
      setNotice("Merchant information updated.");
      setRefreshKey((value) => value + 1);
    } catch (reason) {
      setError(reason.message);
    }
  }

  async function toggleAccountStatus() {
    if (!selectedMerchant) return;
    setError("");
    setNotice("");
    try {
      const merchant = await updateMerchant(token, selectedMerchant.id, {
        is_active: !selectedMerchant.is_active,
      });
      setSelectedMerchant(merchant);
      setNotice(`Account ${merchant.is_active ? "activated" : "deactivated"}.`);
      setRefreshKey((value) => value + 1);
    } catch (reason) {
      setError(reason.message);
    }
  }

  return (
    <main className="admin-page">
      <header className="topbar">
        <div><p className="eyebrow">Platform administration</p><h1>Merchant accounts</h1></div>
        <button className="quiet-button" onClick={onSignOut}>Sign out</button>
      </header>

      <section className="workspace-grid">
        <section className="panel merchant-list-panel">
          <div className="panel-heading">
            <div>
              <h2>Merchants</h2>
              <p className="muted">Showing {merchants.length ? listOffset + 1 : 0}–{listOffset + merchants.length} accounts</p>
            </div>
            <button className="quiet-button" onClick={() => setRefreshKey((value) => value + 1)}>Refresh</button>
          </div>
          {loading && <p className="muted">Loading accounts…</p>}
          {!loading && merchants.length === 0 && <p className="muted">No merchant accounts yet.</p>}
          <ul className="merchant-list">
            {merchants.map((merchant) => (
              <li key={merchant.id}>
                <button className={`merchant-choice ${merchant.id === selectedId ? "selected" : ""}`} onClick={() => setSelectedId(merchant.id)}>
                  <span><strong>{merchant.name}</strong><small>{merchant.is_active ? "Active" : "Deactivated"}</small></span>
                  <span aria-hidden="true">›</span>
                </button>
              </li>
            ))}
          </ul>
          <div className="pagination-row">
            <button className="quiet-button" disabled={listOffset === 0} onClick={() => setListOffset((value) => Math.max(0, value - 50))}>Previous</button>
            <button className="quiet-button" disabled={merchants.length < 50} onClick={() => setListOffset((value) => value + 50)}>Next</button>
          </div>
        </section>

        <div className="details-column">
          <form className="panel create-panel" onSubmit={handleCreate}>
            <h2>Create merchant</h2>
            <div className="inline-form">
              <label className="grow">Merchant name<input maxLength="150" value={newName} onChange={(event) => setNewName(event.target.value)} placeholder="Example Shop" required /></label>
              <button className="primary-button" type="submit">Create account</button>
            </div>
          </form>

          <section className="panel detail-panel">
            {selectedMerchant ? (
              <>
                <div className="panel-heading">
                  <div><p className="eyebrow">Merchant details</p><h2>{selectedMerchant.name}</h2></div>
                  <span className={`status-pill ${selectedMerchant.is_active ? "active" : "inactive"}`}>{selectedMerchant.is_active ? "Active" : "Deactivated"}</span>
                </div>
                <form onSubmit={handleUpdate}>
                  <label>Merchant name<input maxLength="150" value={editName} onChange={(event) => setEditName(event.target.value)} required /></label>
                  <div className="detail-meta"><span>Account ID</span><code>{selectedMerchant.id}</code><span>Created</span><span>{new Date(selectedMerchant.created_at).toLocaleString()}</span></div>
                  <div className="button-row">
                    <button className="primary-button" type="submit">Save changes</button>
                    <button className="quiet-button" type="button" onClick={toggleAccountStatus}>{selectedMerchant.is_active ? "Deactivate account" : "Activate account"}</button>
                  </div>
                </form>
              </>
            ) : <div className="empty-details"><h2>Select a merchant</h2><p className="muted">Choose an account from the list to view or update its details.</p></div>}
          </section>
          {error && <p className="message error" role="alert">{error}</p>}
          {notice && <p className="message success" role="status">{notice}</p>}
        </div>
      </section>
    </main>
  );
}

export default MerchantManagement;
