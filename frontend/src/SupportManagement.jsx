import { useEffect, useId, useRef, useState } from "react";
import { listOrders } from "./api/orders.js";
import { createTicket, getTicket, listAssignees, listTickets, updateTicket } from "./api/support.js";

const pageSize = 10;
const statuses = new Map([
  ["open", "Open"],
  ["in_progress", "In progress"],
  ["resolved", "Resolved"],
  ["closed", "Closed"],
]);

function StatusOptions() {
  return Array.from(statuses, ([value, label]) => <option key={value} value={value}>{label}</option>);
}

function Pagination({ label, page, total, onChange, disabled = false }) {
  return (
    <nav className="pagination" aria-label={label}>
      <button className="secondary" type="button" disabled={disabled || page <= 1} onClick={() => onChange(page - 1)}>Previous</button>
      <span>Page {page}</span>
      <button className="secondary" type="button" disabled={disabled || page * pageSize >= total} onClick={() => onChange(page + 1)}>Next</button>
    </nav>
  );
}

function LinkPicker({ token, name, label, emptyLabel, loadOptions, getLabel, value, disabled }) {
  const fieldId = useId();
  const [page, setPage] = useState(1);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    loadOptions(token, { page, page_size: pageSize })
      .then((data) => { if (active) setResult(data); })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [token, page, loadOptions]);

  function changePage(nextPage) {
    setLoading(true);
    setError("");
    setPage(nextPage);
  }

  const options = result?.items.map((item) => ({ id: item.id, label: getLabel(item) })) ?? [];
  const [selection, setSelection] = useState(value);
  const shownOptions = selection && !options.some((option) => option.id === selection.id)
    ? [selection, ...options]
    : options;

  return (
    <div className="support-picker">
      <div className="support-field">
        <label htmlFor={fieldId}>{label}</label>
        <select
          id={fieldId}
          name={name}
          value={selection?.id ?? ""}
          onChange={(event) => setSelection(shownOptions.find((option) => option.id === event.target.value) ?? null)}
          disabled={disabled}
        >
          <option value="">{emptyLabel}</option>
          {shownOptions.map((option) => <option key={option.id} value={option.id}>{option.label}</option>)}
        </select>
      </div>
      {loading && <small role="status">Loading options…</small>}
      {error && <small role="alert">{error}</small>}
      {result?.total > pageSize && (
        <Pagination label={`${label} options`} page={page} total={result.total} onChange={changePage} disabled={disabled || loading} />
      )}
    </div>
  );
}

function TicketLinks({ token, ticket, disabled }) {
  return (
    <>
      <LinkPicker
        token={token}
        name="order_id"
        label="Order (optional)"
        emptyLabel="No linked order"
        loadOptions={listOrders}
        getLabel={(order) => `${order.external_order_number} · ${order.customer_name}`}
        value={ticket?.order_id ? { id: ticket.order_id, label: ticket.order_number } : null}
        disabled={disabled}
      />
      <LinkPicker
        token={token}
        name="assigned_to_user_id"
        label="Assignee (optional)"
        emptyLabel="Unassigned"
        loadOptions={listAssignees}
        getLabel={(user) => user.email}
        value={ticket?.assigned_to_user_id ? { id: ticket.assigned_to_user_id, label: ticket.assigned_to_email } : null}
        disabled={disabled}
      />
    </>
  );
}

function CreateTicket({ token, onCreated }) {
  const [formVersion, setFormVersion] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    setError("");
    setSaving(true);
    try {
      const ticket = await createTicket(token, {
        ...fields,
        order_id: fields.order_id || null,
        assigned_to_user_id: fields.assigned_to_user_id || null,
      });
      setFormVersion((current) => current + 1);
      onCreated(ticket);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="order-panel">
      <h2>Create a ticket</h2>
      <form key={formVersion} className="order-form request-form" onSubmit={submit}>
        <label>Customer name<input name="customer_name" maxLength={200} required disabled={saving} /></label>
        <label>Customer email<input name="customer_email" type="email" maxLength={254} required disabled={saving} /></label>
        <label>Subject<input name="subject" maxLength={200} required disabled={saving} /></label>
        <label>Description<textarea name="description" rows={4} required disabled={saving} /></label>
        <TicketLinks token={token} disabled={saving} />
        {error && <p className="error" role="alert">{error}</p>}
        <button className="primary-button" type="submit" disabled={saving}>{saving ? "Creating…" : "Create ticket"}</button>
      </form>
    </section>
  );
}

function TicketDetails({ token, ticketId, onClose, onUpdated }) {
  const dialog = useRef(null);
  const [ticket, setTicket] = useState(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    if (!dialog.current.open) dialog.current.showModal();
    let active = true;
    getTicket(token, ticketId)
      .then((data) => { if (active) setTicket(data); })
      .catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [token, ticketId]);

  async function save(event) {
    event.preventDefault();
    const fields = new FormData(event.currentTarget);
    const changes = {};
    for (const name of ["status", "order_id", "assigned_to_user_id"]) {
      const value = fields.get(name) || null;
      if (value !== ticket[name]) changes[name] = value;
    }
    setError("");
    setNotice("");
    if (!Object.keys(changes).length) {
      setNotice("No changes to save.");
      return;
    }

    setSaving(true);
    try {
      setTicket(await updateTicket(token, ticketId, changes));
      setNotice("Ticket updated.");
      onUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <dialog className="order-panel support-dialog" ref={dialog} aria-labelledby="ticket-detail-title" onClose={onClose}>
      <header className="section-heading">
        <h2 id="ticket-detail-title">Ticket details</h2>
        <button className="secondary" type="button" onClick={() => dialog.current.close()}>Close</button>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {!ticket && !error && <p role="status">Loading ticket…</p>}
      {ticket && (
        <>
          <dl className="request-details">
            <dt>Subject</dt><dd>{ticket.subject}</dd>
            <dt>Customer</dt><dd>{ticket.customer_name} · {ticket.customer_email}</dd>
            <dt>Created</dt><dd>{new Date(ticket.created_at).toLocaleString()}</dd>
            <dt>Description</dt><dd className="request-reason">{ticket.description}</dd>
          </dl>
          <form className="order-form" onSubmit={save}>
            <div className="support-field">
              <label htmlFor="ticket-status">Status</label>
              <select id="ticket-status" name="status" defaultValue={ticket.status} disabled={saving}>
                {!statuses.has(ticket.status) && <option value={ticket.status}>{ticket.status}</option>}
                <StatusOptions />
              </select>
            </div>
            <TicketLinks token={token} ticket={ticket} disabled={saving} />
            <button className="primary-button" type="submit" disabled={saving}>{saving ? "Saving…" : "Save changes"}</button>
          </form>
        </>
      )}
    </dialog>
  );
}

export default function SupportManagement({ token, onOrders, onSignOut, onDashboard }) {
  const [list, setList] = useState(null);
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState("");
  const [revision, setRevision] = useState(0);
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    setList(null);
    setError("");
    listTickets(token, { page, page_size: pageSize, status })
      .then((data) => { if (active) setList(data); })
      .catch((err) => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [token, page, status, revision]);

  function onCreated(ticket) {
    setNotice("Ticket created.");
    setStatus("");
    setPage(1);
    setRevision((current) => current + 1);
    setSelectedId(ticket.id);
  }

  function onUpdated() {
    setPage(1);
    setRevision((current) => current + 1);
  }

  return (
    <main className="orders-page">
      <header className="order-topbar">
        <h1>Customer support</h1>
        <div className="merchant-actions">
          <button className="secondary" type="button" onClick={onDashboard}>Dashboard</button>
          <button className="secondary" type="button" onClick={onOrders}>Orders</button>
          <button className="secondary" type="button" onClick={onSignOut}>Sign out</button>
        </div>
      </header>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="order-layout">
        <CreateTicket token={token} onCreated={onCreated} />
        <section className="order-panel">
          <div className="section-heading"><h2>Tickets</h2>{list && <span>{list.total} total</span>}</div>
          <div className="filters">
            <div className="support-field">
              <label htmlFor="ticket-status-filter">Filter by status</label>
              <select id="ticket-status-filter" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}>
                <option value="">All statuses</option>
                <StatusOptions />
              </select>
            </div>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          {!list && !error && <p role="status">Loading tickets…</p>}
          {list && (
            <>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Subject</th><th>Customer</th><th>Status</th><th>Assignee</th><th>Details</th></tr></thead>
                  <tbody>
                    {list.items.map((ticket) => (
                      <tr key={ticket.id}>
                        <td>{ticket.subject}{ticket.order_number && <small>Order {ticket.order_number}</small>}</td>
                        <td>{ticket.customer_name}<small>{ticket.customer_email}</small></td>
                        <td><span className="status">{statuses.get(ticket.status) ?? ticket.status}</span></td>
                        <td>{ticket.assigned_to_email ?? "Unassigned"}</td>
                        <td><button className="text-button" type="button" aria-label={`View ticket: ${ticket.subject}`} onClick={() => setSelectedId(ticket.id)}>View</button></td>
                      </tr>
                    ))}
                    {!list.items.length && <tr><td colSpan={5} className="empty">No tickets match this filter.</td></tr>}
                  </tbody>
                </table>
              </div>
              {list.total > pageSize && <Pagination label="Ticket pages" page={page} total={list.total} onChange={setPage} />}
            </>
          )}
        </section>
      </div>
      {selectedId && <TicketDetails token={token} ticketId={selectedId} onClose={() => setSelectedId(null)} onUpdated={onUpdated} />}
    </main>
  );
}
