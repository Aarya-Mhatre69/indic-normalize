// Indian motifs drawn in code. Lotus vine, temple border and banana leaf live in public/patterns.

/**
 * A sikku-style kolam: dots on a diagonal grid, a diamond of line round each one, and a rounded
 * loop wherever a corner is not shared with a neighbour.
 */
export function Kolam({ size = 5, step = 28, className = '' }) {
  const half = Math.floor(size / 2)
  // A square core plus every other dot one row further out: the single dots become round loops.
  const dots = []
  for (let i = -half; i <= half; i += 1) {
    for (let j = -half; j <= half; j += 1) {
      const outI = Math.abs(i) === half
      const outJ = Math.abs(j) === half
      if (outI && outJ) continue
      if ((outI && (j + half) % 2 === 0) || (outJ && (i + half) % 2 === 0)) continue
      dots.push([(i - j) * step, (i + j) * step])
    }
  }
  const has = new Set(dots.map(([x, y]) => `${x},${y}`))
  const shared = (x, y, [dx, dy]) => (dx
    ? has.has(`${x + dx * step},${y - step}`) || has.has(`${x + dx * step},${y + step}`)
    : has.has(`${x - step},${y + dy * step}`) || has.has(`${x + step},${y + dy * step}`))

  const path = ([x, y]) => {
    const dirs = [[0, -1], [1, 0], [0, 1], [-1, 0]]
    const corner = dirs.map(([dx, dy]) => [x + dx * step, y + dy * step])
    const mid = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
    let d = `M${mid(corner[3], corner[0])}`
    dirs.forEach((dir, k) => {
      const here = corner[k]
      const next = mid(here, corner[(k + 1) % 4])
      const prev = mid(corner[(k + 3) % 4], here)
      if (shared(x, y, dir)) d += `L${here}L${next}`
      else {
        const pull = (p) => [p[0] + dir[0] * step * 0.78, p[1] + dir[1] * step * 0.78]
        d += `C${pull(prev)} ${pull(next)} ${next}`
      }
    })
    return `${d}Z`
  }

  const r = (half * 2 + 1.7) * step
  return (
    <svg className={`kolam ${className}`} viewBox={`${-r} ${-r} ${r * 2} ${r * 2}`} aria-hidden="true">
      <g fill="none" stroke="currentColor" strokeWidth={step * 0.13} strokeLinejoin="round">
        {dots.map((p) => <path key={p.join()} d={path(p)} />)}
      </g>
      <g fill="currentColor">
        {dots.map(([x, y]) => <circle key={`${x},${y}`} cx={x} cy={y} r={step * 0.14} />)}
      </g>
    </svg>
  )
}

export function Border({ flip }) {
  return <div className={`border-band ${flip ? 'border-band--flip' : ''}`} aria-hidden="true" />
}

export function Leaf({ className = '' }) {
  return <img className={`leaf ${className}`} src="/patterns/banana.svg" alt="" aria-hidden="true" />
}
