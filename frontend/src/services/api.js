const BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status }
}

export async function request(path, { token, method = 'GET', body, headers = {} } = {}) {
  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
    ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
  })
  const raw = await response.text()
  let data = null
  try { data = raw ? JSON.parse(raw) : null } catch { data = raw }
  if (!response.ok) {
    const detail = data?.detail || data?.message || `Request failed (${response.status})`
    throw new ApiError(typeof detail === 'string' ? detail : JSON.stringify(detail), response.status)
  }
  return data
}

export const api = {
  createToken: (profile) => request('/api/eval/token', { method: 'POST', body: profile }),
  profile: (token) => request('/api/v1/profile/me', { token }),
  updateProfile: (token, body) => request('/api/v1/profile/me', { token, method: 'PATCH', body }),
  restaurants: (token, filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([,v]) => v !== '' && v !== null && v !== undefined))
    return request(`/api/v1/restaurants/${query.size ? `?${query}` : ''}`, { token })
  },
  menu: (token, id, filters = {}) => {
    const query = new URLSearchParams(Object.entries(filters).filter(([,v]) => v !== '' && v !== null && v !== undefined))
    return request(`/api/v1/restaurants/${encodeURIComponent(id)}/menu${query.size ? `?${query}` : ''}`, { token })
  },
  createCart: (token, restaurant_id) => request('/api/v1/carts/', { token, method: 'POST', body: { restaurant_id } }),
  addCartItem: (token, cartId, dish_id, quantity = 1) => request(`/api/v1/carts/${cartId}/items`, { token, method: 'POST', body: { dish_id, quantity } }),
  getCart: (token, cartId) => request(`/api/v1/carts/${cartId}`, { token }),
  updateCartItem: (token, cartId, itemId, quantity) => request(`/api/v1/carts/${cartId}/items/${itemId}`, { token, method: 'PATCH', body: { quantity } }),
  removeCartItem: (token, cartId, itemId) => request(`/api/v1/carts/${cartId}/items/${itemId}`, { token, method: 'DELETE' }),
  previewOrder: (token, cart_id) => request('/api/v1/orders/preview', { token, method: 'POST', body: { cart_id } }),
  placeOrder: (token, body) => request('/api/v1/orders/', { token, method: 'POST', body }),
  orders: (token) => request('/api/v1/orders/?limit=50&offset=0', { token }),
  trackOrder: (token, id) => request(`/api/v1/orders/${id}/track`, { token }),
  cancelOrder: (token, id) => request(`/api/v1/orders/${id}/cancel`, { token, method: 'POST' }),

  chat: (token, message, conversation_id, cart_id = null) =>
  request('/api/v1/chat/', {
    token,
    method: 'POST',
    body: {
      message,
      conversation_id,
      cart_id: cart_id || null
    }
  })}