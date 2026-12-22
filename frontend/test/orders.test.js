import assert from "node:assert/strict";
import test from "node:test";

import {
  createOrder,
  getOrder,
  listOrders,
  login,
  updateOrder,
} from "../src/api/orders.js";

function mockResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

test("login sends the email and password as form data", async (context) => {
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(url, "http://localhost:8000/api/v1/auth/login");
    assert.equal(options.method, "POST");
    assert.equal(options.headers["Content-Type"], "application/x-www-form-urlencoded");
    assert.equal(options.body, "username=shop%40example.com&password=secret");
    return mockResponse({ access_token: "test-token", token_type: "bearer" });
  });

  const response = await login("shop@example.com", "secret");
  assert.equal(response.access_token, "test-token");
});

test("login reports API network failures clearly", async (context) => {
  context.mock.method(globalThis, "fetch", async () => {
    throw new TypeError("network down");
  });

  await assert.rejects(
    login("shop@example.com", "secret"),
    /Unable to reach the API at http:\/\/localhost:8000/,
  );
});

test("order requests include the bearer token and encode filters", async (context) => {
  context.mock.method(globalThis, "fetch", async (url, options) => {
    assert.equal(
      url,
      "http://localhost:8000/api/v1/orders?page=2&page_size=5&status=shipped&date_from=2025-01-01",
    );
    assert.equal(options.headers.Authorization, "Bearer merchant-token");
    return mockResponse({ items: [], page: 2, page_size: 5, total: 0 });
  });

  const response = await listOrders("merchant-token", {
    page: 2,
    page_size: 5,
    status: "shipped",
    date_from: "2025-01-01",
    date_to: "",
  });
  assert.equal(response.page, 2);
});

test("create, view, and update use the expected order API methods", async (context) => {
  const calls = [];
  context.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({ url, method: options.method, body: options.body });
    return mockResponse({ id: "order-1" });
  });

  await createOrder("token", { external_order_number: "SHOP-1" });
  await getOrder("token", "order-1");
  await updateOrder("token", "order-1", { status: "shipped" });

  assert.deepEqual(
    calls.map(({ url, method }) => ({ url, method })),
    [
      { url: "http://localhost:8000/api/v1/orders", method: "POST" },
      { url: "http://localhost:8000/api/v1/orders/order-1", method: "GET" },
      { url: "http://localhost:8000/api/v1/orders/order-1", method: "PATCH" },
    ],
  );
  assert.equal(calls[0].body, '{"external_order_number":"SHOP-1"}');
  assert.equal(calls[2].body, '{"status":"shipped"}');
});

test("API errors are returned as readable messages", async (context) => {
  context.mock.method(globalThis, "fetch", async () =>
    mockResponse({ detail: "Order not found." }, 404),
  );

  await assert.rejects(getOrder("token", "missing-order"), {
    message: "Order not found.",
  });
});
