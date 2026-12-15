import assert from "node:assert/strict";
import test from "node:test";

import {
  createMerchant,
  getMerchant,
  listMerchants,
  updateMerchant,
} from "../src/api/merchants.js";

function mockResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, json: async () => body };
}

test("merchant requests include the token and expected methods", async (context) => {
  const calls = [];
  context.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({ url, method: options.method, auth: options.headers.Authorization });
    return mockResponse({ id: "merchant-1", name: "Example Shop" });
  });

  await listMerchants("admin-token", { offset: 50, limit: 50 });
  await getMerchant("admin-token", "merchant-1");
  await createMerchant("admin-token", "Example Shop");
  await updateMerchant("admin-token", "merchant-1", { is_active: false });

  assert.deepEqual(calls, [
    { url: "http://localhost:8000/api/v1/merchants?offset=50&limit=50", method: "GET", auth: "Bearer admin-token" },
    { url: "http://localhost:8000/api/v1/merchants/merchant-1", method: "GET", auth: "Bearer admin-token" },
    { url: "http://localhost:8000/api/v1/merchants", method: "POST", auth: "Bearer admin-token" },
    { url: "http://localhost:8000/api/v1/merchants/merchant-1", method: "PATCH", auth: "Bearer admin-token" },
  ]);
});
