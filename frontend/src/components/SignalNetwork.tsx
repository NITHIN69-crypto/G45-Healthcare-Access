import { motion } from 'motion/react'
import { useReducedMotion } from '../hooks'

const nodes = [
  { x: 118, y: 100, r: 4, label: 'household' },
  { x: 250, y: 62, r: 7, label: 'signal' },
  { x: 344, y: 126, r: 4, label: 'pattern' },
  { x: 446, y: 80, r: 8, label: 'care' },
  { x: 530, y: 168, r: 4, label: 'signal' },
  { x: 244, y: 222, r: 4, label: 'household' },
  { x: 394, y: 244, r: 6, label: 'pattern' },
]

export function SignalNetwork() {
  const reduced = useReducedMotion()
  return (
    <div className="signal-network" aria-label="Abstract network showing household signals and care access patterns" role="img">
      <div className="network-kicker mono">LIVE RESEARCH SURFACE / 01</div>
      <svg viewBox="0 0 620 320" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="signalStroke" x1="60" y1="90" x2="560" y2="240" gradientUnits="userSpaceOnUse">
            <stop stopColor="#ff5a1f" stopOpacity="0.06" />
            <stop offset="0.45" stopColor="#ff5a1f" stopOpacity="0.9" />
            <stop offset="1" stopColor="#ff5a1f" stopOpacity="0.08" />
          </linearGradient>
          <radialGradient id="signalGlow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(250 112) rotate(90) scale(110)">
            <stop stopColor="#ff5a1f" stopOpacity="0.18" />
            <stop offset="1" stopColor="#ff5a1f" stopOpacity="0" />
          </radialGradient>
        </defs>
        <circle cx="250" cy="112" r="110" fill="url(#signalGlow)" />
        <path d="M48 250C116 190 138 112 210 104C287 95 296 175 350 138C400 104 412 41 574 62" stroke="#353539" strokeWidth="1" strokeDasharray="2 8" />
        <path d="M68 84C162 73 196 50 250 62C326 79 348 146 446 80C499 44 533 96 574 154" stroke="#28282c" strokeWidth="1" />
        <path d="M103 260C166 224 189 174 244 222C297 268 331 232 394 244C462 257 491 190 562 214" stroke="#2a2a2f" strokeWidth="1" />
        <motion.path d="M78 242C140 196 159 119 244 101C311 85 322 145 384 119C426 101 445 64 545 91" stroke="url(#signalStroke)" strokeWidth="2" strokeLinecap="round" initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: reduced ? 0 : 2.2, ease: 'easeOut' }} />
        {!reduced && <motion.circle cx="244" cy="101" r="6" fill="#ff5a1f" initial={{ opacity: 0 }} animate={{ opacity: [0, 1, 0.45, 1] }} transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut' }} />}
        {nodes.map((node, index) => (
          <g key={node.label + node.x}>
            <circle cx={node.x} cy={node.y} r={node.r + 8} stroke={index === 1 || index === 3 ? '#ff5a1f' : '#4a4a50'} strokeOpacity={index === 1 || index === 3 ? 0.18 : 0.18} />
            <circle cx={node.x} cy={node.y} r={node.r} fill={index === 1 || index === 3 ? '#ff5a1f' : '#89898f'} />
          </g>
        ))}
      </svg>
      <div className="network-footer"><span>Observed response patterns</span><span className="mono">MAHARASHTRA / RURAL</span></div>
    </div>
  )
}
