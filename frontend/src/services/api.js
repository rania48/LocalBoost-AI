// Client de l'API LocalBoost : jeton d'accès en mémoire (jamais dans localStorage),
// rafraîchissement automatique via le cookie HttpOnly lorsque le jeton expire.

let accessToken = null
let refreshing = null
const listeners = new Set()

export function onAuthChange(fn) { listeners.add(fn); return () => listeners.delete(fn) }
function setToken(t) { accessToken = t; listeners.forEach((fn) => fn(!!t)) }
export function hasToken() { return !!accessToken }

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status }
}

async function refresh() {
  if (!refreshing) {
    refreshing = fetch('/api/auth/refresh', { method: 'POST', credentials: 'same-origin' })
      .then(async (r) => { if (!r.ok) throw new ApiError(r.status, 'Session expirée'); setToken((await r.json()).access_token); return true })
      .catch(() => { setToken(null); return false })
      .finally(() => { refreshing = null })
  }
  return refreshing
}

export async function request(path, { method = 'GET', body, raw = false, retry = true } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`
  const res = await fetch(path, { method, headers, credentials: 'same-origin', body: body === undefined ? undefined : JSON.stringify(body) })
  if (res.status === 401 && retry && !path.startsWith('/api/auth/login') && (await refresh())) {
    return request(path, { method, body, raw, retry: false })
  }
  if (!res.ok) {
    let msg = `Erreur ${res.status}`
    try {
      const data = await res.json()
      msg = typeof data.detail === 'string' ? data.detail : (data.detail || []).map((d) => d.msg).join(' · ') || msg
    } catch { /* réponse non JSON */ }
    throw new ApiError(res.status, msg)
  }
  if (raw) return res
  return res.status === 204 ? null : res.json()
}

export const auth = {
  async login(email, password) {
    const data = await request('/api/auth/login', { method: 'POST', body: { email, password }, retry: false })
    setToken(data.access_token)
    return data
  },
  register: (email, password) => request('/api/auth/register', { method: 'POST', body: { email, password } }),
  confirm: (token) => request('/api/auth/confirm', { method: 'POST', body: { token } }),
  resend: (email) => request('/api/auth/resend-confirmation', { method: 'POST', body: { email } }),
  forgot: (email) => request('/api/auth/forgot-password', { method: 'POST', body: { email } }),
  reset: (token, password) => request('/api/auth/reset-password', { method: 'POST', body: { token, password } }),
  me: () => request('/api/auth/me'),
  restore: () => refresh(),
  async logout() { try { await request('/api/auth/logout', { method: 'POST' }) } finally { setToken(null) } },
  changePassword: (current_password, new_password) => request('/api/auth/change-password', { method: 'POST', body: { current_password, new_password } }),
  sessions: () => request('/api/auth/sessions'),
  revokeSession: (id) => request(`/api/auth/sessions/${id}`, { method: 'DELETE' }),
  async deleteAccount(password) { await request('/api/auth/account', { method: 'DELETE', body: { password } }); setToken(null) },
}

export const api = {
  config: () => request('/api/config'),
  businesses: () => request('/api/businesses'),
  business: (id) => request(`/api/businesses/${id}`),
  createBusiness: (b) => request('/api/businesses', { method: 'POST', body: b }),
  updateBusiness: (id, b) => request(`/api/businesses/${id}`, { method: 'PUT', body: b }),
  deleteBusiness: (id) => request(`/api/businesses/${id}`, { method: 'DELETE' }),
  geocode: (id) => request(`/api/businesses/${id}/geocode`, { method: 'POST' }),
  instagramConnect: (id) => request(`/api/businesses/${id}/instagram/connect`),
  instagramDemo: (id) => request(`/api/businesses/${id}/instagram/demo`, { method: 'POST' }),
  instagramCallback: (code, state) => request('/api/instagram/callback', { method: 'POST', body: { code, state } }),
  instagramRevoke: (id) => request(`/api/businesses/${id}/instagram`, { method: 'DELETE' }),
  startAnalysis: (id, language) => request(`/api/businesses/${id}/analyses`, { method: 'POST', body: { language } }),
  analyses: (id) => request(`/api/businesses/${id}/analyses`),
  analysis: (id) => request(`/api/analyses/${id}`),
  updateNiche: (id, label, justification) => request(`/api/niches/${id}`, { method: 'PUT', body: { label, justification } }),
  regeneratePlan: (analysisId, language, parentPlanId = null) => request(`/api/analyses/${analysisId}/plans`, { method: 'POST', body: { language, parent_plan_id: parentPlanId } }),
  nicheDecision: (planId, decision, label) => request(`/api/plans/${planId}/niche-decision`, { method: 'POST', body: { decision, label } }),
  plan: (id) => request(`/api/plans/${id}`),
  async downloadPdf(id, filename) {
    const res = await request(`/api/plans/${id}/pdf`, { raw: true })
    const url = URL.createObjectURL(await res.blob())
    const a = Object.assign(document.createElement('a'), { href: url, download: filename })
    document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url)
  },
  saveResult: (postId, r) => request(`/api/posts/${postId}/result`, { method: 'PUT', body: r }),
  review: (planId) => request(`/api/plans/${planId}/review`, { method: 'POST' }),
  results: (businessId) => request(`/api/businesses/${businessId}/results`),
}

export const admin = {
  users: () => request('/api/admin/users'),
  suspend: (id) => request(`/api/admin/users/${id}/suspend`, { method: 'POST' }),
  reactivate: (id) => request(`/api/admin/users/${id}/reactivate`, { method: 'POST' }),
  alerts: () => request('/api/admin/alerts'),
  verifyAudit: () => request('/api/admin/audit/verify'),
}
