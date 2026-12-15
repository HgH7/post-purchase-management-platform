import assert from "node:assert/strict";
import test from "node:test";

import { createRefund, getRefund, listRefunds, updateRefundStatus } from "../src/api/refunds.js";

function mockResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

test("refund list encodes filters and sends the merchant token", async (context) => {
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(
      url,
      "http://localhost:8000/api/v1/refunds?page=2&page_size=5&status=approved&order_id=order-1",
    );
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    return mockResponse({ items: [], page: 2, page_size: 5, total: 0 });
  });

  const result = await listRefunds("merchant-token", {
    page: 2,
    page_size: 5,
    status: "approved",
    order_id: "order-1",
  });
  assert.equal(result.page, 2);
});

test("create, view, and update call the refund endpoints", async (context) => {
  const calls = [];
  context.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({ path: new URL(url).pathname, method: options.method, body: options.body });
    return mockResponse({ id: "refund-1" });
  });

  const refund = { order_id: "order-1", return_id: "return-1", amount: "12.50", currency: "EUR" };
  await createRefund("merchant-token", refund);
  await getRefund("merchant-token", "refund-1");
  await updateRefundStatus("merchant-token", "refund-1", "approved");

  assert.deepEqual(calls, [
    { path: "/api/v1/refunds", method: "POST", body: JSON.stringify(refund) },
    { path: "/api/v1/refunds/refund-1", method: "GET", body: undefined },
    { path: "/api/v1/refunds/refund-1", method: "PATCH", body: '{"status":"approved"}' },
  ]);
});

test("refund API reports readable errors", async (context) => {
  context.mock.method(globalThis, "fetch", async () =>
    mockResponse({ detail: "Refund not found." }, 404),
  );

  await assert.rejects(getRefund("merchant-token", "missing-refund"), {
    message: "Refund not found.",
  });
});
