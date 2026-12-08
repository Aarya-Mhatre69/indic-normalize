// Hand-drawn SVG illustrations for Nirnay. Colours come from CSS variables so they follow the theme.
const C = {
  paper: 'var(--paper)', buff: 'var(--buff)', buffDark: 'var(--buff-dark)', ink: 'var(--ink)',
  tape: 'var(--tape)', green: 'var(--green)', amber: 'var(--amber)', line: 'var(--rule)', mute: 'var(--mute)',
}
const DEVA = "'Noto Sans Devanagari', 'Noto Sans', sans-serif"

function TextLines({ x, y, w, n, gap = 13, seed = 0 }) {
  return Array.from({ length: n }, (_, i) => {
    const lw = w * (0.62 + (((i + seed) * 37) % 35) / 100)
    return <rect key={i} x={x} y={y + i * gap} width={i === n - 1 ? lw * 0.55 : lw} height="4" rx="2" fill={C.line} />
  })
}

/** Hero: a GR page on a red-taped file, three fields boxed and wired to their extracted values. */
export function HeroArt() {
  return (
    <svg viewBox="0 0 600 500" className="art art--hero" role="img"
      aria-label="A Government Resolution page with its date, GR number and amount highlighted and linked to extracted values">
      <defs>
        <filter id="sh" x="-20%" y="-20%" width="140%" height="140%">
          <feDropShadow dx="0" dy="10" stdDeviation="14" floodColor="#14284b" floodOpacity="0.16" />
        </filter>
        <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse">
          <circle cx="2" cy="2" r="1.4" fill={C.buffDark} opacity="0.5" />
        </pattern>
      </defs>
      

      {/* buff file cover with red tape */}
      <g transform="rotate(-7 250 290)">
        <rect x="95" y="110" width="330" height="360" rx="10" fill={C.buff} filter="url(#sh)" />
        <rect x="95" y="110" width="330" height="40" rx="10" fill={C.buffDark} opacity="0.35" />
        <text x="118" y="137" fontFamily={DEVA} fontSize="15" fill={C.ink} opacity="0.7">नस्ती · वित्त विभाग</text>
        <rect x="95" y="300" width="330" height="16" fill={C.tape} />
        <path d="M132 308 q-30 -26 -42 4 q14 20 42 -4 z M132 308 q30 -26 42 4 q-14 20 -42 -4 z" fill={C.tape} />
        <path d="M127 314 l-12 38 l11 -6 l6 11 z M137 314 l12 38 l-11 -6 l-6 11 z" fill={C.tape} />
        <circle cx="132" cy="308" r="6" fill={C.tape} stroke="#7d2219" strokeWidth="1.5" />
      </g>

      {/* the GR page */}
      <g filter="url(#sh)">
        <rect x="170" y="40" width="270" height="380" rx="6" fill={C.paper} />
      </g>
      <text x="305" y="72" textAnchor="middle" fontFamily={DEVA} fontSize="13" fontWeight="700" fill={C.ink}>महाराष्ट्र शासन</text>
      <text x="305" y="90" textAnchor="middle" fontFamily={DEVA} fontSize="11" fill={C.mute}>वित्त विभाग</text>
      <rect x="196" y="102" width="218" height="20" rx="3" fill="none" stroke={C.green} strokeWidth="2" />
      <text x="202" y="116" fontFamily={DEVA} fontSize="10.5" fill={C.ink}>शासन निर्णय क्र. वित्त-२०२६/प्र.क्र.२६२</text>
      <rect x="196" y="128" width="112" height="19" rx="3" fill="none" stroke={C.green} strokeWidth="2" />
      <text x="202" y="141" fontFamily={DEVA} fontSize="10.5" fill={C.ink}>दिनांक : ०१.१०.२०२६</text>
      <TextLines x={196} y={164} w={218} n={5} />
      <text x="196" y="246" fontFamily={DEVA} fontSize="12" fontWeight="700" fill={C.ink}>शासन निर्णय</text>
      <TextLines x={196} y={258} w={218} n={3} seed={3} />
      <rect x="196" y="296" width="140" height="20" rx="3" fill="#f6e7c9" stroke={C.amber} strokeWidth="2" />
      <text x="202" y="310" fontFamily={DEVA} fontSize="11" fontWeight="600" fill={C.ink}>रु. १५०.०० लक्ष निधी</text>
      <TextLines x={196} y={330} w={218} n={5} seed={6} />

      {/* connectors */}
      <g fill="none" stroke={C.ink} strokeWidth="1.4" strokeDasharray="3 4" opacity="0.55">
        <path d="M414 112 C 470 112, 470 92, 500 92" />
        <path d="M308 137 C 400 150, 450 170, 500 172" />
        <path d="M196 306 C 140 306, 130 350, 96 352" />
      </g>

      {/* extracted chips */}
      <g>
        <rect x="490" y="70" width="104" height="46" rx="10" fill="#fff" stroke={C.green} strokeWidth="1.5" />
        <text x="502" y="88" fontSize="9.5" fill={C.mute} fontFamily="Noto Sans">GR NUMBER</text>
        <text x="502" y="105" fontSize="12" fontWeight="700" fill={C.green} fontFamily="Noto Sans">✓✓ matched</text>
      </g>
      <g>
        <rect x="490" y="150" width="104" height="46" rx="10" fill="#fff" stroke={C.green} strokeWidth="1.5" />
        <text x="502" y="168" fontSize="9.5" fill={C.mute} fontFamily="Noto Sans">ISSUE DATE</text>
        <text x="502" y="185" fontSize="12" fontWeight="700" fill={C.ink} fontFamily="Noto Sans">1 Oct 2026</text>
      </g>
      <g>
        <rect x="6" y="326" width="108" height="52" rx="10" fill="#fff" stroke={C.amber} strokeWidth="1.5" />
        <text x="18" y="345" fontSize="9.5" fill={C.mute} fontFamily="Noto Sans">AMOUNT</text>
        <text x="18" y="366" fontSize="15" fontWeight="800" fill={C.ink} fontFamily="Noto Sans">₹1.5 crore</text>
      </g>

      {/* stamp */}
      <g transform="rotate(-14 470 380)" className="svgstamp">
        <circle cx="470" cy="380" r="50" fill="none" stroke={C.tape} strokeWidth="3" />
        <circle cx="470" cy="380" r="42" fill="none" stroke={C.tape} strokeWidth="1.2" strokeDasharray="2 3" />
        <text x="470" y="374" textAnchor="middle" fontFamily={DEVA} fontSize="14" fontWeight="700" fill={C.tape}>पडताळले</text>
        <text x="470" y="393" textAnchor="middle" fontFamily="Noto Sans" fontSize="10.5" fontWeight="800" letterSpacing="1" fill={C.tape}>READ TWICE</text>
      </g>

      {/* magnifier */}
      <g transform="translate(330 268)">
        <circle cx="0" cy="0" r="30" fill="#ffffff55" stroke={C.ink} strokeWidth="5" />
        <path d="M21 21 L48 48" stroke={C.ink} strokeWidth="9" strokeLinecap="round" />
      </g>
    </svg>
  )
}

/** "Read twice": OCR eye and PDF-text eye converge on one verified value. */
export function ReadTwiceArt() {
  return (
    <svg viewBox="0 0 520 260" className="art" role="img" aria-label="Two independent readings of the same number agree">
      <rect x="10" y="30" width="190" height="80" rx="12" fill="#fff" stroke={C.line} strokeWidth="1.5" />
      <text x="26" y="56" fontSize="11" fill={C.mute} fontFamily="Noto Sans" fontWeight="700">READING 1 · OCR (picture)</text>
      <text x="26" y="88" fontSize="19" fill={C.ink} fontFamily={DEVA} fontWeight="700">रु.१०२,१५,८१,०००</text>

      <rect x="10" y="150" width="190" height="80" rx="12" fill="#fff" stroke={C.line} strokeWidth="1.5" />
      <text x="26" y="176" fontSize="11" fill={C.mute} fontFamily="Noto Sans" fontWeight="700">READING 2 · PDF text</text>
      <text x="26" y="208" fontSize="19" fill={C.ink} fontFamily="Noto Sans Mono, monospace" fontWeight="700">102,15,81,000</text>

      <g fill="none" stroke={C.green} strokeWidth="2.5">
        <path d="M200 70 C 270 70, 270 130, 320 130" />
        <path d="M200 190 C 270 190, 270 130, 320 130" />
      </g>
      <circle cx="320" cy="130" r="7" fill={C.green} />
      <rect x="334" y="92" width="176" height="76" rx="14" fill={C.green} />
      <text x="350" y="120" fontSize="11" fill="#d9f0e3" fontFamily="Noto Sans" fontWeight="700">DIGITS AGREE ✓✓</text>
      <text x="350" y="150" fontSize="22" fill="#fff" fontFamily="Noto Sans" fontWeight="800">₹102.16 crore</text>
    </svg>
  )
}

/** Small line icons for the field cards. */
export function Icon({ name }) {
  const s = { fill: 'none', stroke: 'currentColor', strokeWidth: 1.8, strokeLinecap: 'round', strokeLinejoin: 'round' }
  const paths = {
    subject: <><rect x="5" y="3" width="14" height="18" rx="2" {...s} /><path d="M8 8h8M8 12h8M8 16h5" {...s} /></>,
    dept: <><path d="M3 21h18M5 21V10M19 21V10M9 21v-6h6v6M2 10l10-6 10 6" {...s} /></>,
    number: <><path d="M9 4L7 20M17 4l-2 16M4 9h16M3 15h16" {...s} /></>,
    date: <><rect x="3" y="5" width="18" height="16" rx="2" {...s} /><path d="M3 10h18M8 3v4M16 3v4" {...s} /></>,
    rupee: <><path d="M6 4h12M6 9h12M9 4c6 0 6 10 0 10H6l9 7" {...s} /></>,
    link: <><path d="M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" {...s} /></>,
    eye: <><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z" {...s} /><circle cx="12" cy="12" r="3" {...s} /></>,
    shield: <><path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" {...s} /><path d="M8.5 12l2.5 2.5 4.5-5" {...s} /></>,
    people: <><circle cx="9" cy="8" r="3.5" {...s} /><path d="M2.5 20c.8-3.6 3.4-5.5 6.5-5.5s5.7 1.9 6.5 5.5M16 4.5a3.5 3.5 0 0 1 0 7M18 14.6c2 .7 3.2 2.5 3.6 5.4" {...s} /></>,
    search: <><circle cx="11" cy="11" r="7" {...s} /><path d="M20 20l-4-4" {...s} /></>,
    office: <><rect x="4" y="3" width="16" height="18" rx="1" {...s} /><path d="M8 7h2M14 7h2M8 11h2M14 11h2M10 21v-4h4v4" {...s} /></>,
    news: <><rect x="3" y="5" width="18" height="15" rx="2" {...s} /><path d="M7 9h6M7 13h10M7 16h10M16 8.5h1.5" {...s} /></>,
    download: <><path d="M12 4v11M7 10l5 5 5-5M4 20h16" {...s} /></>,
    lock: <><rect x="5" y="10" width="14" height="11" rx="2" {...s} /><path d="M8 10V7a4 4 0 0 1 8 0v3" {...s} /></>,
  }
  return <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">{paths[name]}</svg>
}

/** A stack of taped files for the closing banner. */
export function FileStackArt() {
  const files = [
    [40, 150, -4, 'नस्ती क्र. ११२'], [30, 110, 3, 'जलसंपदा'], [46, 70, -2, 'नगर विकास'], [36, 30, 5, 'वित्त विभाग'],
  ]
  return (
    <svg viewBox="0 0 330 230" className="art" role="img" aria-label="A stack of government files tied with red tape">
      {files.map(([x, y, r, label], i) => (
        <g key={i} transform={`rotate(${r} 165 ${y + 25})`}>
          <rect x={x} y={y} width="250" height="50" rx="5" fill={i % 2 ? '#e9d9b6' : '#f1e5c9'} stroke="#c9b48a" />
          <rect x={x + 160} y={y} width="12" height="50" fill="#b23a2e" />
          <text x={x + 16} y={y + 31} fontFamily={DEVA} fontSize="14" fill="#14284b">{label}</text>
        </g>
      ))}
    </svg>
  )
}
