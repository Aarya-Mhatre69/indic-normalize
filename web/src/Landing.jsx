import { useEffect, useState } from 'react'
import { api, DEMO, REPO, deptLabel, inr } from './api.js'
import { Border, Kolam, Leaf } from './Patterns.jsx'

export function Logo() {
  return (
    <a href="#/" className="logo" aria-label="Nirnay home">
      <span className="logo__seal deva" aria-hidden="true">नि</span>
      <span>Nirnay</span>
    </a>
  )
}

export function GovStrip() {
  const [size, setSize] = useState(() => Number(localStorage.getItem('nirnay-size')) || 100)
  useEffect(() => {
    document.documentElement.style.fontSize = `${size}%`
    localStorage.setItem('nirnay-size', String(size))
  }, [size])
  return (
    <div className="govstrip">
      <div className="wrap govstrip__in">
        <span>Independent open-source tool. Not an official Government of Maharashtra website{DEMO && '. Read-only demo'}</span>
        <span className="govstrip__size" role="group" aria-label="Text size">
          {[[90, 'A−'], [100, 'A'], [115, 'A+']].map(([v, l]) => (
            <button key={v} onClick={() => setSize(v)} aria-pressed={size === v}>{l}</button>
          ))}
        </span>
      </div>
    </div>
  )
}

const Pill = ({ children }) => <p className="pill"><i aria-hidden="true">✦</i>{children}</p>

/** Live numbers for the page: the document list, metrics, and one well-read GR to show. */
function usePilot() {
  const [data, setData] = useState({ docs: null, metrics: null, show: null })
  useEffect(() => {
    const score = (d) => (d.summary?.by_status?.verified || 0) + 2 * (d.summary?.amounts || 0)
    const set = (patch) => setData((d) => ({ ...d, ...patch }))
    api.metrics().then((metrics) => set({ metrics })).catch(() => {})
    api.list()
      .then((docs) => {
        set({ docs })
        const best = docs.filter((d) => d.status === 'done').sort((a, b) => score(b) - score(a))[0]
        return best ? api.get(best.id).then((show) => set({ show })) : null
      })
      .catch(() => set({ docs: [] }))
  }, [])
  return data
}

function Hero({ pilot }) {
  const [code, setCode] = useState('')
  const [err, setErr] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    try {
      // In the demo a code can only open a GR that is already in the snapshot.
      const known = DEMO && pilot.docs?.find((d) => d.gr_id === code.trim())
      if (known) { window.location.hash = `#/doc/${known.id}`; return }
      await api.importGr(code.trim())
      window.location.hash = '#/app'
    }
    catch (x) { setErr(x.message) }
  }
  const { show, metrics } = pilot
  const fields = show?.result?.fields || []
  const one = (n) => fields.find((f) => f.name === n)
  const biggest = fields
    .filter((f) => f.name === 'amount' && f.status === 'verified')
    .sort((a, b) => Number(b.value) - Number(a.value))[0]
  const href = show ? `#/doc/${show.id}` : '#/app'

  return (
    <section className="hero">
      <Kolam size={5} className="hero__kolam hero__kolam--l" />
      <Kolam size={5} className="hero__kolam hero__kolam--r" />
      <header className="hero__nav">
        <Logo />
        <nav>
          <a href="#/#who">Who it is for</a>
          <a href="#/#facts">What you get</a>
          <a href="#/#check">How it checks</a>
          <a href="#/#recent">Recent GRs</a>
        </nav>
        <a className="btn btn--dark" href="#/app">Open workspace</a>
      </header>

      <div className="hero__copy">
        <Pill><span className="deva">शासन निर्णय, महाराष्ट्र</span></Pill>
        <h1>Read every GR and trace every rupee, with <span className="hero__brand"><span className="logo__seal deva">नि</span>Nirnay</span></h1>
        <form className="pillform" onSubmit={submit}>
          <input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric"
            placeholder="Your 18-digit GR code" pattern="\d{18}" required aria-label="GR code" />
          <button className="btn btn--dark">Read this GR</button>
        </form>
        <p className="hero__hint">
          {err || <>Try <button type="button" className="linkbtn" onClick={() => setCode('202607171739376925')}>202607171739376925</button></>}
        </p>
      </div>

      <div className="hero__cards">
        <a className="hcard hcard--side" href="#/app">
          <div className="hcard__row"><span className="dot">✓</span><span><small>Verified twice</small><b>{metrics?.fields_by_status?.verified ?? '—'} facts</b></span></div>
          <div className="hcard__panel">
            <small>Waiting for a person</small>
            <strong>{metrics?.fields_by_status?.review ?? '—'} <em>facts</em></strong>
            <small>{metrics?.documents ?? '—'} GRs read so far</small>
          </div>
        </a>
        <a className="hcard hcard--main" href={href}>
          <div className="hcard__row">
            <span className="dot">₹</span>
            <span><small>Largest verified amount in one GR</small><b>{show ? deptLabel(one('department')?.value) : 'Waiting for the API'}</b></span>
          </div>
          <strong className="hcard__money">{biggest ? inr(biggest.value) : '₹ —'}</strong>
          {biggest && <span className="tag tag--ok">Verified ×2 · page {biggest.page}</span>}
          <small className="hcard__label">As written on the page</small>
          <p className="hcard__quote deva">{biggest ? biggest.context : 'Start the API to see a real reading here'}</p>
        </a>
        <a className="hcard hcard--side" href={href}>
          <div className="hcard__row"><span className="dot">#</span><span><small>GR code</small><b className="mono">{show?.gr_id || '—'}</b></span></div>
          <div className="hcard__panel">
            <small>Issue date</small>
            <strong>{one('date')?.value || '—'}</strong>
            <small>{fields.length || '—'} facts, each with its page and line</small>
          </div>
        </a>
      </div>
    </section>
  )
}

const DEPTS = ['वित्त', 'नियोजन', 'जलसंपदा', 'ग्राम विकास', 'सार्वजनिक बांधकाम', 'आदिवासी विकास', 'नगर विकास', 'कृषी']

function Departments() {
  return (
    <section className="depts">
      <h2>Piloted on real GRs from <em>8 departments</em></h2>
      <div className="marquee" role="img" aria-label={DEPTS.join(', ')}>
        <div className="marquee__track">
          {[...DEPTS, ...DEPTS].map((d, i) => <span key={i} className="deva"><i>❁</i>{d} विभाग</span>)}
        </div>
      </div>
    </section>
  )
}

const PEOPLE = [
  ['ना', 'नागरिक', 'Citizens', 'Find what was sanctioned for your district, when, and for how much, without reading twenty pages of Marathi.', 'Plain rupee figures'],
  ['प', 'पत्रकार', 'Journalists', 'Follow the money across departments and quote it with the page and line it came from.', 'Citable to the line'],
  ['का', 'कार्यालय', 'Offices', 'Run it on your own server. Documents never leave the building, and every correction is logged.', 'Runs on-premise'],
]

function Who() {
  const [on, setOn] = useState(1)
  return (
    <section className="section lotus" id="who">
      <div className="wrap center">
        <Kolam size={7} className="hang" />
        <Pill>Who it is for</Pill>
        <h2>The simple way to read<br /><em>Government Resolutions</em></h2>
        <div className="tabs" role="group" aria-label="Choose a reader">
          {PEOPLE.map(([, , t], i) => <button key={t} aria-pressed={on === i} onClick={() => setOn(i)}>{t}</button>)}
        </div>
        <div className="people">
          {PEOPLE.map(([badge, mr, t, d, tag], i) => (
            <article key={t} className={`person ${on === i ? 'person--on' : ''}`} onClick={() => setOn(i)}>
              <div className="person__body">
                <span className="person__badge deva">{badge}</span>
                <h3>{t} <small className="deva">{mr}</small></h3>
                <p>{d}</p>
              </div>
              <div className="person__foot"><span>{tag}</span><a href="#/app">Open workspace →</a></div>
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}

// Real readings from GR 202607171739376925 (Urban Development, Nashik Kumbh Mela works).
const FACTS = [
  ['विषय', 'Subject', 'नाशिक-त्र्यंबकेश्वर येथे होणाऱ्या सिंहस्थ कुंभमेळ्याच्या…'],
  ['विभाग', 'Department', 'नगर विकास विभाग'],
  ['क्रमांक', 'GR number', 'नामपा-2025/प्र.क्र.293/नवि-25(कुंभ)'],
  ['दिनांक', 'Issue date', '2026-07-17'],
  ['रक्कम', 'Amount', '₹3000 कोटी = ₹30,00,00,00,000'],
  ['संदर्भ', 'References', '10 earlier GRs and letters'],
]

function Facts() {
  return (
    <section className="section" id="facts">
      <div className="wrap center">
        <Pill>What you get</Pill>
        <h2>Six facts from every GR,<br /><em>always traceable</em></h2>
        <p className="lede">Subject, department, number, date, amounts and references. Click any one in the workspace and see the exact line on the original page.</p>
        <div className="wired">
          <ul className="invoice">
            <li className="invoice__head">
              <span className="dot deva">नि</span>
              <span><b>GR 202607171739376925</b><small>Urban Development · Nashik Kumbh Mela works</small></span>
            </li>
            {FACTS.map(([mr, en, v]) => (
              <li key={en}><small><span className="deva">{mr}</span> {en}</small><span className="deva">{v}</span></li>
            ))}
            <li className="invoice__cta"><a className="btn btn--saffron" href="#/app">Check it yourself</a></li>
          </ul>
        </div>
      </div>
    </section>
  )
}

function Check() {
  return (
    <section className="section lotus" id="check">
      <div className="wrap center">
        <Pill>How it checks</Pill>
        <h2>Every number is read <em>twice</em></h2>
        <p className="lede">
          The text hidden inside most GR PDFs is scrambled, even though the page looks perfect. So Nirnay reads the
          page image itself, then compares the digits with the hidden text.
        </p>
        <div className="orbit">
          <span className="float float--1 deva">दिनांक <b className="tag tag--ok">✓✓</b></span>
          <span className="float float--2 deva">रक्कम <b className="tag tag--ok">✓✓</b></span>
          <span className="float float--3 deva">क्रमांक <b className="tag tag--ok">✓✓</b></span>
          <span className="float float--4 deva">विषय <b className="tag tag--warn">तपासा</b></span>
          <div className="twocard">
            <div className="twocard__bad">
              <small>Hidden text in the PDF</small>
              <p className="deva">शासि निर्गय · नित्त निभाग</p>
              <b className="mono">01.10.2026</b>
            </div>
            <div className="twocard__good">
              <small>Read from the page image</small>
              <p className="deva">शासन निर्णय · वित्त विभाग</p>
              <b className="mono">०१.१०.२०२६</b>
            </div>
            <p className="twocard__verdict">✓ Digits match. Broken words are ignored</p>
          </div>
        </div>
      </div>
    </section>
  )
}

function Export() {
  return (
    <section className="section">
      <div className="wrap split">
        <div>
          <Pill>Export</Pill>
          <h2>From PDF to spreadsheet in <em>seconds</em></h2>
          <p className="lede">A page takes a few seconds on an ordinary computer. Download the facts as CSV or JSON, with page, position and status on every row.</p>
          <div className="chips">
            <span>Marathi opens correctly in Excel</span><span>Rejected facts left out</span><span>One GR or all of them</span>
          </div>
        </div>
        <div className="sheet">
          <div className="sheet__card">
            <div className="hcard__row"><span className="dot">↓</span><span><small>Download</small><b>Every fact read so far</b></span></div>
            <table>
              <thead><tr><th>field</th><th>value</th><th>page</th></tr></thead>
              <tbody>
                <tr><td>date</td><td>2026-07-17</td><td>1</td></tr>
                <tr><td>amount</td><td>30000000000</td><td>1</td></tr>
                <tr><td>department</td><td className="deva">नगर विकास विभाग</td><td>1</td></tr>
              </tbody>
            </table>
            <div className="sheet__btns">
              <a className="btn btn--saffron" href={api.exportUrl('csv')} download>Export CSV</a>
              <a className="btn btn--line" href={api.exportUrl('json')} download>Export JSON</a>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}

const NUMBERS = [
  ['38/38', 'GRs where subject and department were found'],
  ['34/36', 'GR numbers whose digits matched the hidden text'],
  ['32/36', 'issue dates matching the date in the GR code'],
  ['3–6 s', 'to read a page on an ordinary CPU'],
]

function Recent({ docs }) {
  const rows = (docs || []).filter((d) => d.status === 'done').slice(0, 6)
  return (
    <section className="section lotus" id="recent">
      <div className="wrap">
        <div className="center">
          <Pill>Recent GRs</Pill>
          <h2>Straight from the <em>pilot</em></h2>
        </div>
        <div className="table-wrap">
          <table className="gtable">
            <thead><tr><th>Department</th><th>Subject</th><th>Date</th><th>Largest amount</th><th>To check</th><th><span className="sr">Open</span></th></tr></thead>
            <tbody>
              {docs === null && <tr><td colSpan="6" className="empty">Loading</td></tr>}
              {docs !== null && !rows.length && <tr><td colSpan="6" className="empty">No GRs yet. Start the API and import one.</td></tr>}
              {rows.map((d) => {
                const s = d.summary || {}
                return (
                  <tr key={d.id}>
                    <td><b>{deptLabel(s.department)}</b></td>
                    <td><span className="gtable__subj deva">{s.subject || '—'}</span></td>
                    <td className="mono">{s.date || '—'}</td>
                    <td className="mono">{inr(s.amount_max)}</td>
                    <td>{s.by_status?.review ? <span className="st st--review">{s.by_status.review}</span> : <span className="st st--verified">None</span>}</td>
                    <td><a className="tlink" href={`#/doc/${d.id}`}>Open →</a></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <dl className="numbers">
          {NUMBERS.map(([n, d]) => <div key={d}><dt>{n}</dt><dd>{d}</dd></div>)}
        </dl>
        <p className="footnote">Measured on 38 GRs. “Found” is not the same as “correct”: accuracy is counted only from facts a person has reviewed.</p>
      </div>
    </section>
  )
}

function Cta() {
  return (
    <section className="wrap">
      <div className="cta">
        <Leaf className="leaf--a" />
        <Leaf className="leaf--b" />
        <h2>Start reading GRs<br />on your own computer</h2>
        <p>One command, no account, nothing uploaded to anyone else</p>
        <code className="cta__cmd">docker compose up --build</code>
        <div className="cta__btns">
          <a className="btn btn--dark" href="#/app">Open the workspace</a>
          <a className="btn btn--line" href={REPO}>Get the code</a>
        </div>
      </div>
    </section>
  )
}

export function Footer() {
  return (
    <footer className="footer">
      <Border />
      <div className="wrap footer__grid">
        <div>
          <Logo />
          <p>Every rupee in a Government Resolution, sourced to the line.</p>
        </div>
        <div><h4>Product</h4><a href="#/app">Workspace</a><a href="#/#check">How it checks</a><a href="#/#facts">What you get</a></div>
        <div><h4>Data</h4><a href="https://gr.maharashtra.gov.in/1145/Government-Resolutions">Official GR portal</a><a href="https://github.com/orgpedia/mahGRs">orgpedia/mahGRs (MIT)</a></div>
        <div><h4>Built with</h4><a href={REPO}>Source on GitHub</a><span>indic-normalize (MIT)</span><span>Tesseract OCR</span></div>
      </div>
      <div className="wrap footer__legal">
        Nirnay is an independent open-source project. It is not affiliated with, endorsed by, or operated by
        the Government of Maharashtra. Always rely on the original GR for any official purpose.
      </div>
    </footer>
  )
}

export default function Landing() {
  const pilot = usePilot()
  return (
    <>
      <GovStrip />
      <main>
        <Hero pilot={pilot} />
        <Departments />
        <Border />
        <Who />
        <Facts />
        <Check />
        <Export />
        <Recent docs={pilot.docs} />
        <Cta />
      </main>
      <Footer />
    </>
  )
}
