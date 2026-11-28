import { useEffect, useRef } from 'react'
import { SWARAS } from '../api'

interface Props {
  pitchHz: number[]
  hopS: number
  tonicHz: number
  time: number
  shrutiWeights: number[]
}

// 22-shruti positions in cents (SPEC.md, Plan B table), drawn as faint gridlines.
const SHRUTI_CENTS = [0, 90, 112, 182, 204, 294, 316, 386, 408, 498, 520, 590, 612, 702, 792, 814, 884, 906, 996, 1018, 1088, 1110]
const W = 900
const H = 300
const LO = -500 // cents below Sa shown
const HI = 1700

export function PitchView({ pitchHz, hopS, tonicHz, time, shrutiWeights }: Props) {
  const ref = useRef<HTMLCanvasElement>(null)
  const windowS = 12
  useEffect(() => {
    const ctx = ref.current?.getContext('2d')
    if (!ctx) return
    const y = (c: number) => H - ((c - LO) / (HI - LO)) * H
    const t0 = Math.max(0, time - windowS / 2)
    ctx.clearRect(0, 0, W, H)
    ctx.font = '11px system-ui'
    for (let oct = -1200; oct <= 1200; oct += 1200) {
      SHRUTI_CENTS.forEach((c, i) => {
        const yy = y(c + oct)
        if (yy < 0 || yy > H) return
        ctx.strokeStyle = `rgba(128,128,128,${0.1 + 0.6 * (shrutiWeights[i] ?? 0)})`
        ctx.beginPath(); ctx.moveTo(30, yy); ctx.lineTo(W, yy); ctx.stroke()
      })
      SWARAS.forEach((s, k) => {
        const yy = y(k * 100 + oct)
        if (yy < 6 || yy > H - 2) return
        ctx.fillStyle = k === 0 ? '#e0a000' : 'gray'
        ctx.fillText(s, 4, yy + 4)
      })
    }
    ctx.strokeStyle = '#3a8dde'
    ctx.lineWidth = 2
    ctx.beginPath()
    let pen = false
    const first = Math.floor(t0 / hopS)
    const last = Math.min(pitchHz.length, Math.ceil((t0 + windowS) / hopS))
    for (let i = first; i < last; i++) {
      const f = pitchHz[i]
      if (f <= 0) { pen = false; continue }
      const x = 30 + ((i * hopS - t0) / windowS) * (W - 30)
      const yy = y(1200 * Math.log2(f / tonicHz))
      if (pen) ctx.lineTo(x, yy); else ctx.moveTo(x, yy)
      pen = true
    }
    ctx.stroke()
    const px = 30 + ((time - t0) / windowS) * (W - 30)
    ctx.strokeStyle = '#d33'
    ctx.lineWidth = 1
    ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, H); ctx.stroke()
  }, [pitchHz, hopS, tonicHz, time, shrutiWeights])
  return <canvas ref={ref} width={W} height={H} className="pitch" role="img" aria-label="Pitch contour with shruti gridlines" />
}
