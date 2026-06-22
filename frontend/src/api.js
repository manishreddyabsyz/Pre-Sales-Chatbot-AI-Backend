const BASE = '/api'

export async function fetchCollections() {
  const r = await fetch(`${BASE}/collections`)
  if (!r.ok) throw new Error('Failed to fetch collections')
  return r.json()
}

export async function fetchFiles(slug) {
  const r = await fetch(`${BASE}/collections/${slug}/files`)
  if (!r.ok) throw new Error('Failed to fetch files')
  return r.json()
}

export async function uploadFile(slug, file) {
  const form = new FormData()
  form.append('file', file)
  const r = await fetch(`${BASE}/collections/${slug}/upload`, { method: 'POST', body: form })
  if (!r.ok) {
    const err = await r.json().catch(() => ({}))
    throw new Error(err.detail || 'Upload failed')
  }
  return r.json()
}

export async function deleteFile(slug, fileId) {
  const r = await fetch(`${BASE}/collections/${slug}/files/${fileId}`, { method: 'DELETE' })
  if (!r.ok) throw new Error('Delete failed')
  return r.json()
}

export async function reindexCollection(slug) {
  const r = await fetch(`${BASE}/collections/${slug}/reindex`, { method: 'POST' })
  if (!r.ok) {
    const err = await r.json().catch(() => ({}))
    throw new Error(err.detail || 'Reindex failed')
  }
  return r.json()
}
