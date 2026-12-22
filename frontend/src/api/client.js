const apiBaseUrl =
  import.meta.env?.VITE_API_BASE_URL || "http://localhost:8000";

export async function apiRequest(path, options = {}) {
  const headers = { ...options.headers };
  let body = options.body;

  if (options.token) {
    headers.Authorization = `Bearer ${options.token}`;
  }

  if (body instanceof URLSearchParams) {
    headers["Content-Type"] = "application/x-www-form-urlencoded";
    body = body.toString();
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${apiBaseUrl}${path}`, {
      method: options.method || "GET",
      headers,
      body,
    });
  } catch (error) {
    throw new Error(
      `Unable to reach the API at ${apiBaseUrl}. Check the API URL and your network connection.`,
      { cause: error },
    );
  }

  let result;
  try {
    result = await response.json();
  } catch (error) {
    throw new Error(
      response.ok
        ? "The API returned an invalid response."
        : `The API request failed with HTTP ${response.status}.`,
      { cause: error },
    );
  }
  if (!response.ok) {
    const detail = Array.isArray(result.detail)
      ? result.detail.map((item) => item.msg).join("; ")
      : result.detail;
    throw new Error(detail || "The request could not be completed.");
  }

  return result;
}
