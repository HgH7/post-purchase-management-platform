import { apiRequest } from "./client.js";

const ticketsPath = "/api/v1/support/tickets";

export function listTickets(token, { page = 1, page_size = 20, status = "" } = {}) {
  const query = new URLSearchParams({ page, page_size });
  if (status) query.set("status", status);
  return apiRequest(`${ticketsPath}?${query}`, { token });
}

export function listAssignees(token, { page = 1, page_size = 20 } = {}) {
  const query = new URLSearchParams({ page, page_size });
  return apiRequest(`/api/v1/support/assignees?${query}`, { token });
}

export function createTicket(token, data) {
  return apiRequest(ticketsPath, { token, method: "POST", body: data });
}

export function getTicket(token, ticketId) {
  return apiRequest(`${ticketsPath}/${ticketId}`, { token });
}

export function updateTicket(token, ticketId, changes) {
  return apiRequest(`${ticketsPath}/${ticketId}`, { token, method: "PATCH", body: changes });
}
