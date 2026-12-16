import { apiRequest } from "./client.js";

const returnsPath = "/api/v1/returns";

export function listReturns(token, { page = 1, page_size = 20, status = "", order_id = "" } = {}) {
  const query = new URLSearchParams({ page, page_size });
  if (status) query.set("status", status);
  if (order_id) query.set("order_id", order_id);
  return apiRequest(`${returnsPath}?${query}`, { token });
}

export function createReturn(token, request) {
  return apiRequest(returnsPath, { method: "POST", token, body: request });
}

export function getReturn(token, requestId) {
  return apiRequest(`${returnsPath}/${requestId}`, { token });
}

export function updateReturnStatus(token, requestId, status) {
  return apiRequest(`${returnsPath}/${requestId}`, {
    method: "PATCH",
    token,
    body: { status },
  });
}
