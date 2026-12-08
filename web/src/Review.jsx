import { useEffect, useMemo, useState } from 'react'
import { api, deptLabel, inr, STATUS_LABEL } from './api.js'
import { AppBar } from './Workspace.jsx'

const GROUPS = [
  ['subject', 'Subject'], ['department', 'Department'], ['doc_kind', 'Document type'],
  ['gr_number', 'GR number'], ['date', 'Issue date'], ['amount', 'Amounts'], ['reference', 'References'],
]
const FILTERS = [['all', 'All'], ['review', 'Needs review'], ['verified', 'Verified ×2'], ['done', 'Reviewed']]
const REVIEWED = new Set(['accepted', 'corrected', 'rejected'])

function pct(v, total) { return `${(v / total) * 100}%` }

function Box({ bbox, page, cls }) {
  const [x0, y0, x1, y1] = bbox
  return (
    <div className={`box ${cls}`} style={{
      left: pct(x0 - 2, page.width), top: pct(y0 - 2, page.height),
      width: pct(x1 - x0 + 4, page.width), height: pct(y1 - y0 + 4, page.height),
    }} />
  )
}

function FieldCard({ f, hot, onHover, onAct }) {
  const [editing, setEditing] = useState(false)
  const [val, setVal] = useState(f.value)
  const isNum = f.name === 'amount' || f.name === 'date'
  const shown = f.name === 'amount' ? `${inr(f.value)}  ·  ${Number(f.value).toLocaleString('en-IN')}` : f.value
  return (
    <div className={`field ${hot ? 'field--hot' : ''}`} onMouseEnter={() => onHover(f)} onClick={() => onHover(f, true)}>
      <div className="field__top">
        <div className={`field__value ${isNum ? 'field__value--num' : ''}`}>{shown}</div>
        <span className={`st st--${f.status}`}>{STATUS_LABEL[f.status] || f.status}</span>
      </div>
      <div className="field__raw">read as <code>{f.raw.length > 90 ? `${f.raw.slice(0, 90)}…` : f.raw}</code> · p.{f.page} · {f.source}</div>
      {f.context && f.name !== 'reference' && <div className="field__ctx">{f.context.slice(0, 220)}</div>}
      {f.context && f.name === 'reference' && <div className="field__ctx">{f.context.slice(0, 160)}</div>}
      <div className="field__foot">
        <span className="conf" title="OCR confidence of the source line"><span><i style={{ width: `${f.confidence * 100}%` }} /></span>{f.confidence.toFixed(2)}</span>
        {f.checks?.length > 0 && <span className="checks">✓ {f.checks.join(' · ')}</span>}
        {!REVIEWED.has(f.status) && (
          <span className="actions" onClick={(e) => e.stopPropagation()}>
            <button className="btn btn--primary" onClick={() => onAct(f, 'accept')}>Accept</button>
            <button className="btn btn--outline" onClick={() => setEditing(true)}>Correct</button>
            <button className="btn btn--outline" onClick={() => onAct(f, 'reject')}>✕</button>
          </span>
        )}
      </div>
      {editing && (
        <form className="edit" onClick={(e) => e.stopPropagation()}
          onSubmit={(e) => { e.preventDefault(); onAct(f, 'correct', val); setEditing(false) }}>
          <input autoFocus value={val} onChange={(e) => setVal(e.target.value)} />
          <button className="btn btn--secondary">Save</button>
          <button type="button" className="btn btn--outline" onClick={() => setEditing(false)}>Cancel</button>
        </form>
      )}
    </div>
  )
}

export default function Review({ id }) {
  const [doc, setDoc] = useState(null)
  const [err, setErr] = useState(null)
  const [pageNo, setPageNo] = useState(1)
  const [hot, setHot] = useState(null)
  const [filter, setFilter] = useState('all')
  const [showLines, setShowLines] = useState(false)

  useEffect(() => { api.get(id).then(setDoc).catch((e) => setErr(e.message)) }, [id])

  const fields = doc?.result?.fields || []
  const pages = doc?.result?.pages || []
  const page = pages[pageNo - 1]
  const visible = useMemo(() => fields.filter((f) => {
    if (filter === 'review') return f.status === 'review'
    if (filter === 'verified') return f.status === 'verified'
    if (filter === 'done') return REVIEWED.has(f.status)
    return true
  }), [fields, filter])

  const onHover = (f, jump) => { setHot(f.id); if (jump || f.page !== pageNo) setPageNo(f.page) }
  const onAct = async (f, action, value) => {
    try {
      const updated = await api.review(id, f.id, action, value)
      setDoc((d) => ({ ...d, result: { ...d.result, fields: d.result.fields.map((x) => (x.id === f.id ? updated : x)) } }))
    } catch (e) { setErr(e.message) }
  }

  if (err) return <><AppBar><a href="#/app">Workspace</a></AppBar><p className="notice notice--err" style={{ margin: 28 }}>{err}</p></>
  if (!doc) return <><AppBar><a href="#/app">Workspace</a></AppBar><p className="empty" style={{ padding: 28 }}>Loading…</p></>

  const get = (n) => fields.find((f) => f.name === n)?.value
  const counts = fields.reduce((a, f) => ({ ...a, [f.status]: (a[f.status] || 0) + 1 }), {})
  const pageFields = fields.filter((f) => f.page === pageNo)

  return (
    <>
      <AppBar>
        <a href="#/app">Workspace</a> / <span>{doc.gr_id || doc.filename}</span>
      </AppBar>
      <div className="review">
        <section className="viewer">
          <div className="viewer__tabs">
            {pages.map((p) => (
              <button key={p.number} className={p.number === pageNo ? 'on' : ''} onClick={() => setPageNo(p.number)}>
                Page {p.number}{p.verdict !== 'ok' ? ' ·' : ''}
              </button>
            ))}
            <label><input type="checkbox" checked={showLines} onChange={(e) => setShowLines(e.target.checked)} /> show OCR lines</label>
          </div>
          {page && (
            <div className="page" style={{ maxWidth: 820 }}>
              <img src={api.pageUrl(id, pageNo)} alt={`Page ${pageNo}`} />
              {showLines && page.lines.map((ln, i) => <Box key={i} bbox={ln.bbox} page={page} cls="box--line" />)}
              {pageFields.map((f) => (
                <Box key={f.id} bbox={f.bbox} page={page} cls={`box--${f.status} ${hot === f.id ? 'box--hot' : ''}`} />
              ))}
            </div>
          )}
          {page && page.verdict !== 'ok' && (
            <p className="panel__sub" style={{ textAlign: 'center', marginTop: 10 }}>
              This page&apos;s embedded text layer is {page.verdict}: words were read by OCR ({doc.engine}); digits were cross-checked against the layer.
            </p>
          )}
        </section>
        <aside className="panel">
          <h2>{deptLabel(get('department'))}</h2>
          <p className="panel__sub">{get('gr_number') || doc.gr_id} · {get('date') || 'no date'} · {fields.length} fields</p>
          <div className="filters">
            <a className="btn btn--secondary" href={`/api/documents/${id}/export.csv`} download>Export CSV</a>
            <a className="btn btn--outline" href={`/api/documents/${id}/export.json`} download>Export JSON</a>
          </div>
          <div className="filters">
            {FILTERS.map(([k, label]) => (
              <button key={k} className={`chip ${filter === k ? 'chip--on' : ''}`} onClick={() => setFilter(k)}>
                {label}{k === 'review' && counts.review ? ` (${counts.review})` : ''}
              </button>
            ))}
          </div>
          {GROUPS.map(([name, label]) => {
            const fs = visible.filter((f) => f.name === name)
            if (!fs.length) return null
            return (
              <div className="group" key={name}>
                <h4>{label}<i>{fs.length}</i></h4>
                {fs.map((f) => <FieldCard key={f.id} f={f} hot={hot === f.id} onHover={onHover} onAct={onAct} />)}
              </div>
            )
          })}
          {!visible.length && <p className="empty">Nothing in this filter.</p>}
        </aside>
      </div>
    </>
  )
}
