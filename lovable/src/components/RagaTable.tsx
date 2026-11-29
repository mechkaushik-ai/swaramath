import type { RagaScore } from '@/lib/engine'

// Blend of four scorers (SPEC.md): pitch-class distribution, Markov transitions, TDMS, k-NN.
export function RagaTable({ ragas }: { ragas: RagaScore[] }) {
  const f = (v: number) => v.toFixed(3)
  return (
    <section className="rounded-xl border bg-card p-4" aria-label="Raga ranking">
      <h3 className="mb-2 text-lg font-semibold">Raga ranking</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-sm tabular-nums">
          <thead className="text-left text-muted-foreground">
            <tr><th className="py-1">Raga</th><th>Score</th><th>PCD</th><th>Markov</th><th>TDMS</th><th>ML</th></tr>
          </thead>
          <tbody>
            {ragas.map((r, i) => (
              <tr key={r.name} className={`border-t ${i === 0 ? 'font-semibold' : ''}`}>
                <td className="py-1">{r.name}</td><td>{f(r.score)}</td><td>{f(r.pcd_cosine)}</td>
                <td>{f(r.markov_similarity)}</td><td>{f(r.tdms_similarity)}</td><td>{f(r.ml_probability)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
