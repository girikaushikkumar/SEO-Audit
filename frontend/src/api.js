const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  const payload = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(payload.detail || "Request failed");
  }

  return payload;
}

export async function startAudit(url) {
  return request("/audit", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function fetchAudit(auditId) {
  return request(`/audit/${auditId}`);
}
