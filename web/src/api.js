// The hosted demo is static files: a snapshot of the pilot, built by scripts/build_demo.py.
export const DEMO = import.meta.env.VITE_DEMO === '1'
export const REPO = 'https://github.com/Aarya-Mhatre69/indic-normalize'
const READ_ONLY = 'This is a read-only demo. Run Nirnay on your own computer to import and review GRs.'

async function req(path, opts) {
  const r = await fetch(DEMO ? path : `/api${path}`, opts)
  if (!r.ok) {
    let msg = `${r.status}`
    try { msg = (await r.json()).detail || msg } catch { /* not json */ }
    throw new Error(msg)
  }
  return r.json()
}

const live = {
  list: () => req('/documents'),
  get: (id) => req(`/documents/${id}`),
  metrics: () => req('/metrics'),
  importGr: (gr_id) => req('/documents/import', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gr_id }),
  }),
  upload: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return req('/documents', { method: 'POST', body: fd })
  },
  review: (id, fieldId, action, value) => req(`/documents/${id}/fields/${fieldId}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ action, value }),
  }),
  pageUrl: (id, n) => `/api/documents/${id}/pages/${n}.png`,
  exportUrl: (fmt, id) => (id ? `/api/documents/${id}/export.${fmt}` : `/api/export.${fmt}`),
}

const readOnly = () => Promise.reject(new Error(READ_ONLY))

const demo = {
  list: () => req('/demo/documents.json'),
  get: (id) => req(`/demo/docs/${encodeURIComponent(id)}.json`),
  metrics: () => req('/demo/metrics.json'),
  importGr: readOnly,
  upload: readOnly,
  review: readOnly,
  pageUrl: (id, n) => `/demo/pages/${id}-${n}.webp`,
  exportUrl: (fmt, id) => `/demo/export/${id || 'all'}.${fmt}`,
}

export const api = DEMO ? demo : live

// Department folder names -> short Marathi + English labels.
export const DEPTS = {
  'वित्त विभाग': 'Finance',
  'नियोजन विभाग': 'Planning',
  'जलसंपदा विभाग': 'Water Resources',
  'ग्राम विकास विभाग': 'Rural Development',
  'सार्वजनिक बांधकाम विभाग': 'Public Works',
  'आदिवासी विकास विभाग': 'Tribal Development',
  'नगर विकास विभाग': 'Urban Development',
}

const DEPT_KEYS = [
  ['वित्त', 'Finance'], ['नियोजन', 'Planning'], ['जलसंपदा', 'Water Resources'], ['ग्राम विकास', 'Rural Development'],
  ['सार्वजनिक बांधकाम', 'Public Works'], ['आदिवासी', 'Tribal Development'], ['नगर विकास', 'Urban Development'],
  ['कृषि', 'Agriculture'], ['कृषी', 'Agriculture'], ['गृह', 'Home'], ['महसूल', 'Revenue'], ['सहकार', 'Co-operation'],
]

/** English short label for a Marathi department line ("कृषि, पशुसंवर्धन, ... विभाग" -> "Agriculture"). */
export function deptLabel(dept) {
  if (!dept) return 'GR'
  const hit = DEPT_KEYS.find(([k]) => dept.includes(k))
  return hit ? hit[1] : 'GR'
}

export function inr(v) {
  if (v == null) return '—'
  const n = Number(v)
  if (n >= 1e7) return `₹${(n / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 2 })} Cr`
  if (n >= 1e5) return `₹${(n / 1e5).toLocaleString('en-IN', { maximumFractionDigits: 2 })} L`
  return `₹${n.toLocaleString('en-IN')}`
}

export const STATUS_LABEL = {
  verified: 'Verified ×2', auto: 'Auto', review: 'Needs review',
  accepted: 'Accepted', corrected: 'Corrected', rejected: 'Rejected',
}
