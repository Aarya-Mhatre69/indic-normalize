import { useCallback, useEffect, useState } from 'react'
import { api, DEMO, REPO, deptLabel, inr } from './api.js'
import { GovStrip, Logo } from './Landing.jsx'

export function AppBar({ children, metrics }) {
  return (
    <>
    <GovStrip />
    <header className="appbar">
      <Logo />
      <div className="appbar__crumb">{children}</div>
      {metrics && (
        <div className="kpis">
          <div className="kpi"><b>{metrics.documents}</b>GRs processed</div>
          <div className="kpi"><b>{metrics.fields_by_status?.verified || 0}</b>digits verified ×2</div>
          <div className="kpi"><b>{metrics.fields_by_status?.review || 0}</b>in review queue</div>
          <div className="kpi">
            <b>{metrics.reviewed_accuracy == null ? '—' : `${Math.round(metrics.reviewed_accuracy * 100)}%`}</b>
            accuracy on {metrics.reviews} reviews
          </div>
        </div>
      )}
    </header>
    </>
  )
}

const ORDER = ['verified', 'accepted', 'auto', 'corrected', 'review', 'rejected']

export function StatusBar({ byStatus }) {
  const total = Object.values(byStatus || {}).reduce((a, b) => a + b, 0) || 1
  return (
    <div>
      <div className="bar">
        {ORDER.filter((k) => byStatus?.[k]).map((k) => (
          <i key={k} className={`c-${k}`} style={{ width: `${(byStatus[k] / total) * 100}%` }} title={`${k}: ${byStatus[k]}`} />
        ))}
      </div>
      <div className="bar__legend">
        {byStatus?.verified || 0} verified · {byStatus?.auto || 0} auto · {byStatus?.review || 0} review
      </div>
    </div>
  )
}

export default function Workspace() {
  const [docs, setDocs] = useState(null)
  const [metrics, setMetrics] = useState(null)
  const [grId, setGrId] = useState('')
  const [msg, setMsg] = useState(null)
  const [busy, setBusy] = useState(false)

  const load = useCallback(() => {
    api.list().then(setDocs).catch((e) => { setDocs([]); setMsg({ err: true, text: `API unreachable: ${e.message}` }) })
    api.metrics().then(setMetrics).catch(() => {})
  }, [])
  useEffect(() => { load() }, [load])
  // Poll while anything is still being read.
  useEffect(() => {
    if (!docs?.some((d) => d.status === 'queued' || d.status === 'processing')) return
    const t = setInterval(load, 2500)
    return () => clearInterval(t)
  }, [docs, load])

  const run = async (fn, label) => {
    setBusy(true); setMsg(null)
    try { await fn(); setMsg({ text: `${label}: reading now. OCR takes ~3 s per page.` }); load() }
    catch (e) { setMsg({ err: true, text: e.message }) }
    finally { setBusy(false) }
  }

  return (
    <>
      <AppBar metrics={metrics}><a href="#/">Home</a> / <span>Workspace</span></AppBar>
      <main className="ws">
        <div className="ws__head">
          <div>
            <p className="eyebrow">कार्यक्षेत्र · Workspace</p>
            <h1>Government Resolutions</h1>
            <p className="lede">{DEMO ? 'Open any of the pilot GRs to see what was read, and where on the page.' : 'Import a GR by its code, then open it to check what was read.'}</p>
          </div>
          {DEMO ? <a className="btn btn--saffron" href={REPO}>Run it with your own GRs</a> : (
          <form className="import" onSubmit={(e) => { e.preventDefault(); run(() => api.importGr(grId.trim()), `GR ${grId}`) }}>
            <input value={grId} onChange={(e) => setGrId(e.target.value)} placeholder="18-digit GR code" pattern="\d{18}" required />
            <button className="btn btn--primary" disabled={busy}>Import</button>
            <label className="btn btn--secondary">
              Upload PDF
              <input type="file" accept="application/pdf" hidden
                onChange={(e) => e.target.files[0] && run(() => api.upload(e.target.files[0]), e.target.files[0].name)} />
            </label>
          </form>
          )}
        </div>
        <div className="ws__tools">
          <a className="btn btn--outline" href={api.exportUrl('csv')} download>Export all as CSV</a>
          <a className="btn btn--outline" href={api.exportUrl('json')} download>Export all as JSON</a>
        </div>
        {msg && <p className={`notice ${msg.err ? 'notice--err' : 'notice--ok'}`}>{msg.text}</p>}
        <div className="doclist">
          {docs === null && <p className="empty">Loading…</p>}
          {docs?.length === 0 && <p className="empty">No documents yet. Import a GR by its code, e.g. 202610011147080405.</p>}
          {docs?.map((d) => {
            const s = d.summary || {}
            return (
              <a key={d.id} className="docrow" href={d.status === 'done' ? `#/doc/${d.id}` : undefined}>
                <span className="docrow__dept">{deptLabel(s.department)}</span>
                <span className="docrow__subj">{s.subject || d.error || d.filename}</span>
                <span className="docrow__meta"><b>{d.gr_id || d.id}</b>{s.date || '—'}</span>
                <span className="docrow__meta"><b>{inr(s.amount_max)}</b>{s.amounts || 0} amounts</span>
                {d.status === 'done'
                  ? <StatusBar byStatus={s.by_status} />
                  : <span className={`st st--${d.status}`}>{d.status}</span>}
              </a>
            )
          })}
        </div>
      </main>
    </>
  )
}
