import { apiRequest } from "./client.js";

const refundsPath = "/api/v1/refunds";

export function listRefunds(token, { page = 1, page_size = 20, status = "", order_id = "" } = {}) {
  const query = new URLSearchParams({ page, page_size });
  if (status) query.set("status", status);
  if (order_id) query.set("order_id", order_id);
  return apiRequest(`${refundsPath}?${query}`, { token });
}

export function createRefund(token, refund) {
  return apiRequest(refundsPath, { method: "POST", token, body: refund });
}

export function getRefund(token, refundId) {
  return apiRequest(`${refundsPath}/${refundId}`, { token });
}

export function updateRefundStatus(token, refundId, status) {
  return apiRequest(`${refundsPath}/${refundId}`, {
    method: "PATCH",
    token,
    body: { status },
  });
}
