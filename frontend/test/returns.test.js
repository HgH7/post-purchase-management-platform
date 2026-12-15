import assert from "node:assert/strict";
import test from "node:test";

import { createReturn, getReturn, listReturns, updateReturnStatus } from "../src/api/returns.js";

test("request lists send pagination, status, and the merchant token", async (context) => {
  const result = { page: 2, page_size: 5, total: 6, items: [{ id: "request-1" }] };
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url, "http://localhost:8000/api/v1/returns?page=2&page_size=5&status=approved&order_id=order-1");
    assert.equal(options.method, "GET");
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    return { ok: true, json: async () => result };
  });

  assert.deepEqual(await listReturns("merchant-token", {
    page: 2,
    page_size: 5,
    status: "approved",
    order_id: "order-1",
  }), result);
});

test("create, view, and update use the returns API contract", async (context) => {
  const calls = [];
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    calls.push({ path: new URL(url).pathname, method: options.method, body: options.body });
    return { ok: true, json: async () => ({ id: "request-1" }) };
  });

  const request = { order_id: "order-1", request_type: "exchange", reason: "Wrong size" };
  await createReturn("merchant-token", request);
  await getReturn("merchant-token", "request-1");
  await updateReturnStatus("merchant-token", "request-1", "approved");

  assert.deepEqual(calls, [
    { path: "/api/v1/returns", method: "POST", body: JSON.stringify(request) },
    { path: "/api/v1/returns/request-1", method: "GET", body: undefined },
    { path: "/api/v1/returns/request-1", method: "PATCH", body: '{"status":"approved"}' },
  ]);
});
