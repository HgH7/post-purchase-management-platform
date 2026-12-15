import { apiRequest } from "./client.js";

export function login(email, password) {
  const form = new URLSearchParams({ username: email, password });
  return apiRequest("/api/v1/auth/login", { method: "POST", body: form });
}

export function getCurrentUser(token) {
  return apiRequest("/api/v1/auth/me", { token });
}

export function listOrders(token, filters = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") {
      query.set(key, value);
    }
  }
  const queryString = query.size ? `?${query.toString()}` : "";
  return apiRequest(`/api/v1/orders${queryString}`, { token });
}

export function getOrder(token, orderId) {
  return apiRequest(`/api/v1/orders/${orderId}`, { token });
}

export function createOrder(token, order) {
  return apiRequest("/api/v1/orders", {
    method: "POST",
    token,
    body: order,
  });
}

export function updateOrder(token, orderId, changes) {
  return apiRequest(`/api/v1/orders/${orderId}`, {
    method: "PATCH",
    token,
    body: changes,
  });
}
