import { useEffect, useRef } from 'react'

interface Props {
  matrix: number[][]
  size?: number
  labels?: string[]
  title: string
}

// Canvas heatmap: rows = from, columns = to. Square-root scaling keeps small values visible.
export function Heatmap({ matrix, size = 240, labels, title }: Props) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const ctx = ref.current?.getContext('2d')
    if (!ctx || matrix.length === 0) return
    const n = matrix.length
    const max = Math.max(...matrix.flat(), 1e-12)
    const cell = size / n
    ctx.clearRect(0, 0, size, size)
    matrix.forEach((row, i) =>
      row.forEach((v, j) => {
        const t = Math.sqrt(v / max)
        ctx.fillStyle = `hsl(${250 - 200 * t} 70% ${15 + 55 * t}%)`
        ctx.fillRect(j * cell, i * cell, Math.ceil(cell), Math.ceil(cell))
      }),
    )
  }, [matrix, size])
  return (
    <figure className="space-y-1">
      <figcaption className="text-sm font-medium">{title}</figcaption>
      <canvas ref={ref} width={size} height={size} role="img" aria-label={title} className="rounded" />
      {labels && (
        <div className="flex justify-between text-xs text-muted-foreground" style={{ width: size }}>
          {labels.map((l) => <span key={l}>{l}</span>)}
        </div>
      )}
    </figure>
  )
}
