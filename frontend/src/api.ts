const API = import.meta.env.VITE_API_URL || ''

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, { ...init, credentials: 'include', headers: { 'Content-Type': 'application/json', ...init?.headers } })
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try { const body = await response.json(); message = body.detail || message } catch { /* keep status message */ }
    throw new Error(message)
  }
  const type = response.headers.get('content-type') || ''
  return (type.includes('application/json') ? response.json() : response.text()) as Promise<T>
}

export const downloadUrl = (analysisId: string, kind: string) => `${API}/api/analysis/${analysisId}/export/${kind}`
