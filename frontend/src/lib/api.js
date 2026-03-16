const API = 'http://127.0.0.1:8000/api'

export async function startSystem() {
  return fetch(`${API}/start`, { method: 'POST' })
}

export async function stopSystem() {
  return fetch(`${API}/stop`, { method: 'POST' })
}

export async function applyConfig(payload) {
  return fetch(`${API}/config`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function toggleFleet(spacecraft_id) {
  return fetch(`${API}/fleet/toggle`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ spacecraft_id }),
  })
}
