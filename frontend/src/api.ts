const BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'
export const getToken = () => localStorage.getItem('vm_token') || ''
async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  headers.set('Content-Type', 'application/json')
  if (getToken()) headers.set('Authorization', `Bearer ${getToken()}`)
  const res = await fetch(`${BASE}${path}`, { ...options, headers })
  if (!res.ok) { const body = await res.json().catch(() => ({})); throw new Error(body.detail || `Request failed (${res.status})`) }
  return res.json()
}
export const api = {
  auth: (body: object, mode: 'login' | 'register') => request<any>(`/auth/${mode}`, { method: 'POST', body: JSON.stringify(body) }),
  me: () => request<any>('/auth/me'),
  startups: () => request<any[]>('/startups'),
  analyses: () => request<any[]>('/analyses'),
  createStartup: (body: object) => request<any>('/startups', { method: 'POST', body: JSON.stringify(body) }),
  analyze: (id: number) => request<any>(`/startups/${id}/analyze`, { method: 'POST' }),
  analysis: (id: number) => request<any>(`/analysis/${id}`),
  agents: (id: number) => request<any[]>(`/analysis/${id}/agents`),
  feedback: (id: number, feedback: string) => request<any>(`/analysis/${id}/feedback`, { method: 'POST', body: JSON.stringify({ feedback }) }),
  download: async (id: number) => {
    const res = await fetch(`${BASE}/analysis/${id}/export`, { headers: { Authorization: `Bearer ${getToken()}` } })
    if (!res.ok) throw new Error('The PDF is not ready yet')
    const url = URL.createObjectURL(await res.blob()); const a = document.createElement('a'); a.href = url; a.download = `venturemind-report-${id}.pdf`; a.click(); URL.revokeObjectURL(url)
  },
}
