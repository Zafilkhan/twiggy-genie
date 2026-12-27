const API=import.meta.env.VITE_API_URL||'http://localhost:8000';

export async function request(path, token, options = {}) {
  const response = await fetch(API + path, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {})
    }
  });
  const data = await response.json().catch(() => ({ detail: response.statusText || 'Request failed' }));
  if (!response.ok) {
    const message = data.detail || `Request failed (${response.status})`;
    if (response.status === 401 && token) {
      window.dispatchEvent(new CustomEvent('twiggy:auth-expired', { detail: { message } }));
    }
    const error = new Error(message);
    error.status = response.status;
    throw error;
  }
  return data;
}
export { API };
