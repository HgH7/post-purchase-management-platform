import assert from "node:assert/strict";
import test from "node:test";

import { createTicket, getTicket, listAssignees, listTickets, updateTicket } from "../src/api/support.js";

test("support lists send pagination, status, and merchant authentication", async (context) => {
  const urls = [];
  const result = { items: [], page: 2, page_size: 5, total: 7 };
  context.mock.method(globalThis, "fetch", async (url, options) => {
    urls.push(url);
    assert.equal(options.method, "GET");
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    return { ok: true, json: async () => result };
  });

  assert.deepEqual(await listTickets("merchant-token", { page: 2, page_size: 5, status: "in_progress" }), result);
  assert.deepEqual(await listAssignees("merchant-token", { page: 2, page_size: 5 }), result);
  assert.deepEqual(urls, [
    "http://localhost:8000/api/v1/support/tickets?page=2&page_size=5&status=in_progress",
    "http://localhost:8000/api/v1/support/assignees?page=2&page_size=5",
  ]);
});

test("ticket API preserves customer details and explicit link removal", async (context) => {
  const calls = [];
  const result = { id: "ticket-1" };
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    calls.push({ path: new URL(url).pathname, method: options.method, body: options.body });
    return { ok: true, json: async () => result };
  });
  const payload = {
    customer_name: "Taylor Customer",
    customer_email: "taylor@example.com",
    subject: "Missing item",
    description: "One item was missing.",
    order_id: "order-1",
    assigned_to_user_id: "user-1",
  };
  const changes = { status: "resolved", order_id: null, assigned_to_user_id: null };

  assert.deepEqual(await createTicket("merchant-token", payload), result);
  assert.deepEqual(await getTicket("merchant-token", "ticket-1"), result);
  assert.deepEqual(await updateTicket("merchant-token", "ticket-1", changes), result);
  assert.deepEqual(calls, [
    { path: "/api/v1/support/tickets", method: "POST", body: JSON.stringify(payload) },
    { path: "/api/v1/support/tickets/ticket-1", method: "GET", body: undefined },
    { path: "/api/v1/support/tickets/ticket-1", method: "PATCH", body: JSON.stringify(changes) },
  ]);
});
