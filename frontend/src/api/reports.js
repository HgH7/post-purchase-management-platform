import { apiRequest } from "./client.js";

function queryString(filters = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") query.set(key, value);
  }
  return query.size ? `?${query}` : "";
}

export function getReportSummary(token, filters) {
  return apiRequest(`/api/v1/reports/summary${queryString(filters)}`, { token });
}

export function getOrderReport(token, filters) {
  return apiRequest(`/api/v1/reports/orders${queryString(filters)}`, { token });
}

export function getReturnReport(token, filters) {
  return apiRequest(`/api/v1/reports/returns${queryString(filters)}`, { token });
}

export function getRefundReport(token, filters) {
  return apiRequest(`/api/v1/reports/refunds${queryString(filters)}`, { token });
}
