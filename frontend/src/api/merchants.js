import { apiRequest } from "./client.js";

export function listMerchants(token, { offset = 0, limit = 50 } = {}) {
  return apiRequest(`/api/v1/merchants?offset=${offset}&limit=${limit}`, { token });
}

export function getMerchant(token, merchantId) {
  return apiRequest(`/api/v1/merchants/${merchantId}`, { token });
}

export function createMerchant(token, name) {
  return apiRequest("/api/v1/merchants", {
    method: "POST",
    token,
    body: { name },
  });
}

export function updateMerchant(token, merchantId, changes) {
  return apiRequest(`/api/v1/merchants/${merchantId}`, {
    method: "PATCH",
    token,
    body: changes,
  });
}
