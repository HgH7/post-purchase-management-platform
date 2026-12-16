import assert from "node:assert/strict";
import test from "node:test";

import { getOrderReport, getRefundReport, getReportSummary, getReturnReport } from "../src/api/reports.js";

function mockResponse(body, status = 200) {
  return { ok: status >= 200 && status < 300, json: async () => body };
}

test("report requests use merchant bearer auth and optional date filters", async (context) => {
  const calls = [];
  context.mock.method(globalThis, "fetch", async (url, options) => {
    calls.push({ url, authorization: options.headers.Authorization });
    return mockResponse({ total_orders: 0 });
  });
  await getReportSummary("merchant-token");
  await getOrderReport("merchant-token", { date_from: "2025-01-01", date_to: "" });
  await getReturnReport("merchant-token", { date_from: "2025-01-01", date_to: "2025-01-31" });
  await getRefundReport("merchant-token");

  assert.deepEqual(calls, [
    { url: "http://localhost:8000/api/v1/reports/summary", authorization: "Bearer merchant-token" },
    { url: "http://localhost:8000/api/v1/reports/orders?date_from=2025-01-01", authorization: "Bearer merchant-token" },
    { url: "http://localhost:8000/api/v1/reports/returns?date_from=2025-01-01&date_to=2025-01-31", authorization: "Bearer merchant-token" },
    { url: "http://localhost:8000/api/v1/reports/refunds", authorization: "Bearer merchant-token" },
  ]);
});

test("report API errors surface to the screen", async (context) => {
  context.mock.method(globalThis, "fetch", async () => mockResponse({ detail: "Report unavailable." }, 503));
  await assert.rejects(getReportSummary("token"), { message: "Report unavailable." });
});
