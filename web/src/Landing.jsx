import { useEffect, useMemo, useState } from 'react'
import { api, deptLabel, inr, STATUS_LABEL } from './api.js'
import { HeroArt } from './Illustrations.jsx'

// Unsplash photos (Unsplash License). Mumbai light and Mantralaya paperwork.
const PHOTO = {
  gateway: '1595658658481-d53d3f999875', // Gateway of India under an open sky
  bmc: '1566552881560-0be862a7c445', // BMC headquarters, rain-wet street
  folders: '1750935578389-6e1445f5fd8d', // red file folders on a shelf
  tabs: '1771173479042-810085465e49', // stack of paper full of sticky tabs
}
export const photo = (key, w = 1600) => `https://images.unsplash.com/photo-${PHOTO[key]}?auto=format&fit=crop&w=${w}&q=72`

export function Logo() {
  return (
    <a href="#/" className="logo" aria-label="Nirnay home">
      <span className="logo__seal" aria-hidden="true">नि</span>
      <span className="logo__words"><b>Nirnay</b><small className="deva">निर्णय</small></span>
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
        <span>Independent open-source tool. Not an official Government of Maharashtra website</span>
        <span className="govstrip__size" role="group" aria-label="Text size">
          {[[90, 'A−'], [100, 'A'], [115, 'A+']].map(([v, l]) => (
            <button key={v} onClick={() => setSize(v)} aria-pressed={size === v}>{l}</button>
          ))}
        </span>
      </div>
    </div>
  )
}

function TopNav() {
  return (
    <header className="pillnav">
      <Logo />
      <nav className="pillnav__links">
        <a href="#/#how">How it works</a>
        <a href="#/#facts">What you get</a>
        <a href="#/#recent">Recent GRs</a>
        <a href="#/#numbers">Pilot numbers</a>
      </nav>
      <a className="btn btn--ink" href="#/app">Open workspace</a>
    </header>
  )
}

/* ---------- the live GR that rises out of the hero ---------- */

const PICK = ['gr_number', 'date', 'amount', 'department', 'reference']
const NAME = { gr_number: 'GR number', date: 'Issue date', amount: 'Amount', reference: 'Reference', department: 'Department' }

function useShowcase() {
  const [doc, setDoc] = useState(null)
  useEffect(() => {
    const score = (d) => (d.summary?.by_status?.verified || 0) + 2 * (d.summary?.amounts || 0)
    api.list()
      .then((ds) => {
        const best = ds.filter((d) => d.status === 'done').sort((a, b) => score(b) - score(a))[0]
        return best ? api.get(best.id) : null
      })
      .then((d) => d?.result && setDoc(d))
      .catch(() => {})
  }, [])
  return doc
}

export function Stamp({ small }) {
  return (
    <span className={`stamp ${small ? 'stamp--sm' : ''}`} aria-label="Verified twice">
      <span className="deva">पडताळले</span><b>×2</b>
    </span>
  )
}

function factLabel(f) {
  if (f.name === 'amount') return inr(f.value)
  if (f.name === 'department') return deptLabel(f.value)
  return f.value
}

function LiveGR() {
  const doc = useShowcase()
  const view = useMemo(() => {
    if (!doc) return null
    const fields = doc.result.fields
    // Show the page with the widest mix of facts (number, date, amounts), not just the most amounts.
    const kinds = {}
    fields.filter((f) => PICK.includes(f.name)).forEach((f) => { (kinds[f.page] ||= new Set()).add(f.name) })
    const pageNo = Number(Object.entries(kinds).sort((a, b) => b[1].size - a[1].size || a[0] - b[0])[0][0])
    const page = doc.result.pages[pageNo - 1]
    const onPage = fields.filter((f) => f.page === pageNo)
    const facts = [...PICK.map((n) => onPage.find((f) => f.name === n)), ...onPage.filter((f) => f.name === 'amount')]
      .filter((f, i, a) => f && a.indexOf(f) === i).slice(0, 5)
      .sort((a, b) => PICK.indexOf(a.name) - PICK.indexOf(b.name))
    const counts = fields.reduce((a, f) => ({ ...a, [f.status]: (a[f.status] || 0) + 1 }), {})
    return { pageNo, page, facts, counts, total: fields.length, dept: fields.find((f) => f.name === 'department')?.value }
  }, [doc])

  if (!view) return <div className="live live--art"><HeroArt /></div>
  const { page, pageNo, facts, counts, total, dept } = view
  const pct = (v, t) => `${(v / t) * 100}%`
  return (
    <a className="live" href={`#/doc/${doc.id}`} aria-label="Open this GR in the review workspace">
      <div className="live__bar">
        <span className="live__crumb"><b>{deptLabel(dept)}</b> GR {doc.gr_id}</span>
        <span className="live__counts">
          <span className="st st--verified">{counts.verified || 0} verified</span>
          <span className="st st--review">{counts.review || 0} to check</span>
          <span className="live__total">{total} facts · page {pageNo}</span>
        </span>
      </div>
      <div className="live__body">
        <div className="live__page">
          <div className="live__sheet">
            <img src={api.pageUrl(doc.id, pageNo)} alt={`Page ${pageNo} of GR ${doc.gr_id}`} />
            {facts.map((f) => {
              const [x0, y0, x1, y1] = f.bbox
              return (
                <i key={f.id} className={`box box--${f.status}`} style={{
                  left: pct(x0 - 3, page.width), top: pct(y0 - 3, page.height),
                  width: pct(x1 - x0 + 6, page.width), height: pct(y1 - y0 + 6, page.height),
                }} />
              )
            })}
          </div>
        </div>
        <ul className="live__facts">
          {facts.map((f) => (
            <li key={f.id}>
              <small>{NAME[f.name]} · page {f.page}</small>
              <span className={`live__val ${f.name === 'amount' || f.name === 'date' ? 'mono' : 'deva'}`}>{factLabel(f)}</span>
              {f.status === 'verified' ? <Stamp small /> : <span className={`st st--${f.status}`}>{STATUS_LABEL[f.status]}</span>}
            </li>
          ))}
        </ul>
      </div>
    </a>
  )
}

function Hero() {
  const [code, setCode] = useState('')
  const [err, setErr] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    setErr(null)
    try { await api.importGr(code.trim()); window.location.hash = '#/app' }
    catch (x) { setErr(x.message) }
  }
  return (
    <section className="scene" style={{ '--scene': `url(${photo('gateway', 2200)})` }}>
      <TopNav />
      <div className="scene__copy">
        <p className="scene__kicker deva">शासन निर्णय, महाराष्ट्र</p>
        <h1>Read every GR<br />trace every rupee</h1>
        <p className="scene__mr deva">प्रत्येक रक्कम, दिनांक आणि संदर्भ, मूळ पानावरील ओळीसह</p>
        <form className="search" onSubmit={submit}>
          <input value={code} onChange={(e) => setCode(e.target.value)} inputMode="numeric"
            placeholder="Paste an 18-digit GR code (संकेतांक)" pattern="\d{18}" required aria-label="GR code" />
          <button className="btn btn--tape">Read this GR</button>
        </form>
        <p className="scene__hint">
          {err ? <span className="err">{err}</span> : <>Try <button type="button" className="linkbtn" onClick={() => setCode('202607171739376925')}>202607171739376925</button>, printed at the foot of every GR</>}
        </p>
      </div>
      <div className="scene__rise"><LiveGR /></div>
      <span className="scene__credit">Gateway of India, Mumbai · Unsplash</span>
    </section>
  )
}

function Proof() {
  return (
    <section className="wrap proof" aria-label="At a glance">
      <p className="proof__lede">
        Nirnay reads a Government Resolution PDF, pulls out the facts that matter, and shows exactly
        where on the page each one came from. Anything it is unsure of goes to a person.
      </p>
      <dl className="proof__stats">
        <div><dt>101,086</dt><dd>public GRs on record</dd></div>
        <div><dt>38</dt><dd>GRs in the pilot, 8 departments</dd></div>
        <div><dt>3.5 s</dt><dd>to read a page on an ordinary CPU</dd></div>
      </dl>
    </section>
  )
}

const STEPS = [
  ['Fetched', 'from gr.maharashtra.gov.in by its code', 'done'],
  ['Pages read', 'Marathi read from the page image (OCR)', 'done'],
  ['Digits checked', 'compared with the PDF’s own hidden text', 'done'],
  ['Ready for review', '13% of pilot facts needed a person', 'now'],
  ['Exported', 'CSV or JSON, page and line for each fact', 'todo'],
]

function ReadTwice() {
  return (
    <section className="section" id="how">
      <div className="wrap twice">
        <div className="twice__copy">
          <p className="kicker">How it works</p>
          <h2>The PDF looks right. Its hidden text is wrong</h2>
          <p className="lede">
            Most GR PDFs are made from Word files, and the text hidden inside them is scrambled. The page looks
            perfect to you, while a computer copying it gets broken Marathi. So Nirnay reads the page image
            itself, then checks every digit against the hidden text.
          </p>
          <div className="twice__stamp"><Stamp /><span>Two independent readings agree on the digits. Anything else waits for a person.</span></div>
        </div>
        <div className="compare">
          <figure className="compare__card compare__card--bad">
            <figcaption>Hidden text in the PDF</figcaption>
            <p className="deva">शासि निर्गय<br />नदिाांक : 01.10.2026<br />नित्त निभाग</p>
            <span className="st st--review">Broken words</span>
          </figure>
          <figure className="compare__card compare__card--good">
            <figcaption>What Nirnay reads from the page</figcaption>
            <p className="deva">शासन निर्णय<br />दिनांक : ०१.१०.२०२६<br />वित्त विभाग</p>
            <Stamp small />
          </figure>
          <ol className="tracker" aria-label="Processing stages of a GR">
            <li className="tracker__head"><b>GR 202610011147080405</b><small>Finance · 2 pages</small></li>
            {STEPS.map(([t, d, s]) => (
              <li key={t} className={`tracker__step tracker__step--${s}`}><i /><div><b>{t}</b><small>{d}</small></div></li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  )
}

// Example values are real readings from GR 202607171739376925 (Urban Development, Nashik Kumbh Mela works).
const FACTS = [
  ['विषय', 'Subject', 'What the GR is about, in its own words', 'नाशिक-त्र्यंबकेश्वर येथे होणाऱ्या सिंहस्थ कुंभमेळ्याच्या…', 'deva'],
  ['विभाग', 'Department', 'Which Mantralaya department issued it', 'नगर विकास विभाग → Urban Development', 'deva'],
  ['क्रमांक', 'GR number', 'The official reference, digits checked against the file', 'नामपा-2025/प्र.क्र.293/नवि-25(कुंभ)', 'deva'],
  ['दिनांक', 'Issue date', 'Checked against the date encoded in the GR code', '17 जुलै 2026 → 2026-07-17', 'mono'],
  ['रक्कम', 'Amounts', 'Lakh and crore, converted to exact rupees', '₹3000 कोटी → ₹30,00,00,00,000', 'mono'],
  ['संदर्भ', 'References', 'Earlier GRs and letters this one builds on', '10 found, 2025-07-10 to 2026-07-06', 'mono'],
]

function Facts() {
  return (
    <section className="section section--raised" id="facts">
      <div className="wrap">
        <div className="sechead">
          <p className="kicker">What you get</p>
          <h2>Six facts from every GR, each with its page and line</h2>
        </div>
        <ol className="ledger">
          {FACTS.map(([mr, en, d, ex, cls], i) => (
            <li key={en}>
              <span className="ledger__n mono">{String(i + 1).padStart(2, '0')}</span>
              <span className="ledger__mr">{mr}</span>
              <span className="ledger__en"><b>{en}</b><small>{d}</small></span>
              <span className={`ledger__ex ${cls}`}>{ex}</span>
            </li>
          ))}
        </ol>
        <p className="footnote">Examples are real readings from GR 202607171739376925, Urban Development</p>
      </div>
    </section>
  )
}

function Shelf() {
  return (
    <section className="shelf" style={{ '--shelf': `url(${photo('folders', 2000)})` }}>
      <div className="wrap shelf__in">
        <div className="shelf__card">
          <p className="shelf__big">101,086</p>
          <h2>GRs on the public record, and counting</h2>
          <p>
            Each one is a Marathi PDF that can sanction crores. Finding one amount or one date by hand means
            opening the file and reading. Nirnay does that first read, and tells you which facts it is sure of.
          </p>
          <a className="btn btn--ink" href="https://github.com/orgpedia/mahGRs">Browse the dataset</a>
        </div>
      </div>
    </section>
  )
}

const WHO = [
  ['Citizens and journalists', 'Find what was sanctioned, when, and for how much, without reading twenty pages of Marathi.'],
  ['Researchers and NGOs', 'Track funds across departments and years with data you can cite down to the line.'],
  ['Department offices', 'Run it on your own server. Documents never leave the building.'],
]

function Who() {
  return (
    <section className="section" id="who">
      <div className="wrap who">
        <img className="who__img" src={photo('tabs', 1000)} alt="A tall stack of paper full of coloured sticky tabs" loading="lazy" />
        <div>
          <p className="kicker">Who it is for</p>
          <h2>For anyone who has searched a GR for one number</h2>
          <ul className="who__list">
            {WHO.map(([t, d]) => <li key={t}><b>{t}</b><span>{d}</span></li>)}
          </ul>
        </div>
      </div>
    </section>
  )
}

function Recent() {
  const [docs, setDocs] = useState(null)
  useEffect(() => { api.list().then(setDocs).catch(() => setDocs([])) }, [])
  const rows = (docs || []).filter((d) => d.status === 'done').slice(0, 8)
  return (
    <section className="section section--raised" id="recent">
      <div className="wrap">
        <div className="sechead sechead--row">
          <div>
            <p className="kicker">Recent GRs</p>
            <h2>Straight from the pilot</h2>
          </div>
          <a className="btn btn--line" href="#/app">All GRs in the workspace</a>
        </div>
        <div className="table-wrap">
          <table className="gtable">
            <thead>
              <tr><th>Department</th><th>Subject</th><th>Date</th><th>Largest amount</th><th>To check</th><th><span className="sr">Open</span></th></tr>
            </thead>
            <tbody>
              {docs === null && <tr><td colSpan="6" className="empty">Loading</td></tr>}
              {docs !== null && !rows.length && <tr><td colSpan="6" className="empty">No GRs yet. Start the API and import one.</td></tr>}
              {rows.map((d) => {
                const s = d.summary || {}
                return (
                  <tr key={d.id}>
                    <td><b>{deptLabel(s.department)}</b></td>
                    <td className="deva gtable__subj">{s.subject || '—'}</td>
                    <td className="mono">{s.date || '—'}</td>
                    <td className="mono">{inr(s.amount_max)}</td>
                    <td>{s.by_status?.review ? <span className="st st--review">{s.by_status.review}</span> : <span className="st st--verified">None</span>}</td>
                    <td><a className="tlink" href={`#/doc/${d.id}`}>Open</a></td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}

const NUMBERS = [
  ['38/38', 'GRs where subject and department were found'],
  ['34/36', 'GR numbers whose digits matched the hidden text'],
  ['32/36', 'issue dates matching the date in the GR code'],
  ['84', 'amounts found in 23 GRs, converted to exact rupees'],
]

function Numbers() {
  return (
    <section className="section" id="numbers">
      <div className="wrap numbers">
        <div>
          <p className="kicker">Pilot numbers</p>
          <h2>What 38 real GRs showed</h2>
          <p className="lede">
            “Found” is not the same as “correct”. Accuracy is counted only from facts a person has reviewed
            in the workspace, never from the machine’s own confidence.
          </p>
        </div>
        <dl className="numgrid">
          {NUMBERS.map(([n, d]) => <div key={d}><dt>{n}</dt><dd>{d}</dd></div>)}
        </dl>
      </div>
      <div className="wrap deptstrip" aria-label="Departments in the pilot">
        {['वित्त', 'नियोजन', 'जलसंपदा', 'ग्राम विकास', 'सार्वजनिक बांधकाम', 'आदिवासी विकास', 'नगर विकास', 'कृषी'].map((n) => (
          <span key={n} className="deva">{n} विभाग</span>
        ))}
      </div>
    </section>
  )
}

function Cta() {
  return (
    <section className="wrap">
      <div className="cta" style={{ '--cta': `url(${photo('bmc', 2000)})` }}>
        <div className="cta__card">
          <h2>Have a GR to check? Paste its code</h2>
          <p>Runs on your own computer. No account, and nothing is uploaded to anyone else.</p>
          <div className="cta__btns">
            <a className="btn btn--tape" href="#/app">Open the workspace</a>
            <a className="btn btn--line" href="https://gr.maharashtra.gov.in/1145/Government-Resolutions">Official GR portal</a>
          </div>
        </div>
        <span className="scene__credit">BMC headquarters, Mumbai · Unsplash</span>
      </div>
    </section>
  )
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="wrap footer__grid">
        <div>
          <Logo />
          <p className="footer__tag">Every rupee in a GR, sourced to the line</p>
        </div>
        <div><h4>Product</h4><a href="#/app">Workspace</a><a href="#/#how">How it works</a><a href="#/#facts">What you get</a></div>
        <div><h4>Data</h4><a href="https://gr.maharashtra.gov.in/1145/Government-Resolutions">Official GR portal</a><a href="https://github.com/orgpedia/mahGRs">orgpedia/mahGRs (MIT)</a></div>
        <div><h4>Credits</h4><span>indic-normalize (MIT), Tesseract OCR</span><span>Photos from Unsplash</span><a href="https://github.com/heydamir/unslop">Design pass: unslop by Damir Sokolovsky (@heydamir), CC BY 4.0</a></div>
      </div>
      <div className="wrap footer__legal">
        Nirnay is an independent open-source project. It is not affiliated with, endorsed by, or operated by
        the Government of Maharashtra. Always rely on the original GR for any official purpose.
      </div>
    </footer>
  )
}

export default function Landing() {
  return (
    <>
      <GovStrip />
      <main>
        <Hero />
        <Proof />
        <ReadTwice />
        <Facts />
        <Shelf />
        <Who />
        <Recent />
        <Numbers />
        <Cta />
      </main>
      <Footer />
    </>
  )
}
