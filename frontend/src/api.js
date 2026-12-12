// Thin API client. All requests go through `request()`, which turns every
// failure mode into a clear, readable Error message — a non-JSON or empty
// error body, or an unreachable backend, no longer surfaces as a cryptic
// "Unexpected end of JSON input".
const API = import.meta.env.VITE_API_URL || "";

// Turn a non-OK Response into an Error with a helpful message.
async function toError(r) {
  let msg = `Request failed (HTTP ${r.status})`;
  let body = "";
  try {
    body = await r.text();
  } catch {
    /* ignore */
  }
  if (body) {
    try {
      const j = JSON.parse(body);
      const detail = j.detail ?? j.message ?? j.error;
      if (Array.isArray(detail)) {
        msg = detail.map((d) => d.msg || JSON.stringify(d)).join(", ");
      } else if (detail) {
        msg = String(detail);
      }
    } catch {
      msg = body.length > 300 ? `${body.slice(0, 300)}…` : body;
    }
  } else {
    msg = `No response from the API (HTTP ${r.status}). Is the backend running on port 8000?`;
  }
  return new Error(msg);
}

async function request(path, { method = "GET", body, token, headers = {} } = {}) {
  const h = { ...headers };
  if (body !== undefined) h["Content-Type"] = "application/json";
  if (token) h["Authorization"] = `Bearer ${token}`;

  let r;
  try {
    r = await fetch(`${API}${path}`, {
      method,
      headers: h,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    // Network-level failure (backend down, wrong port, CORS).
    throw new Error(
      `Cannot reach the API at ${API || window.location.origin}. ` +
        "Is the backend running? Start it with `python run.py` (port 8000)."
    );
  }

  if (!r.ok) throw await toError(r);

  // Successful responses are JSON, but tolerate an empty body.
  const text = await r.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

export const login = (email, password) =>
  request("/api/v1/auth/login", { method: "POST", body: { email, password } });

export const register = (payload) =>
  request("/api/v1/auth/register", { method: "POST", body: payload });

export const apiGet = (path, token) => request(path, { token });

export const apiPost = (path, body, token) =>
  request(path, { method: "POST", body: body || {}, token });

export const apiPatch = (path, body, token) =>
  request(path, { method: "PATCH", body: body || {}, token });

export const apiPut = (path, body, token) =>
  request(path, { method: "PUT", body: body || {}, token });

export const apiDelete = (path, token) =>
  request(path, { method: "DELETE", token });
