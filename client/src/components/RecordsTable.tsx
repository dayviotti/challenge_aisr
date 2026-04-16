import { useState } from 'react'
import type { NormalizedRecord } from '../types'

function AiTracePanel({ trace }: { trace: NonNullable<NormalizedRecord['ai_trace']> }) {
  return (
    <div className="mt-2 p-3 bg-purple-50 border border-purple-200 rounded-lg text-xs space-y-1">
      <div className="flex items-center gap-2 mb-1">
        <span className="inline-flex px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 font-semibold text-xs">IA</span>
        <span className="font-mono text-purple-800 font-medium">{trace.model}</span>
        {trace.prompt_tokens != null && (
          <span className="text-purple-500">
            {trace.prompt_tokens}↑ / {trace.completion_tokens ?? '?'}↓ tokens
          </span>
        )}
      </div>
      {trace.rationale && (
        <p className="text-gray-700 italic leading-snug">"{trace.rationale}"</p>
      )}
    </div>
  )
}

export default function RecordsTable({ records }: { records: NormalizedRecord[] }) {
  const [expanded, setExpanded] = useState<Set<number>>(new Set())

  if (records.length === 0) {
    return <p className="text-gray-500 text-sm">No normalized records.</p>
  }

  const toggle = (row: number) =>
    setExpanded(prev => {
      const next = new Set(prev)
      next.has(row) ? next.delete(row) : next.add(row)
      return next
    })

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            {['Fila', 'ID', 'Fecha', 'Moneda', 'Monto', 'Tipo', 'Rol', 'Email', 'IA', ''].map(h => (
              <th key={h} className="px-3 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-100">
          {records.map(rec => {
            const isExpanded = expanded.has(rec.row_number)
            return (
              <>
                <tr
                  key={rec.row_number}
                  className={rec.ai_trace ? 'bg-purple-50/20 hover:bg-purple-50/40' : 'hover:bg-gray-50'}
                >
                  <td className="px-3 py-2 font-mono text-xs text-gray-500">{rec.row_number}</td>
                  <td className="px-3 py-2 font-mono text-xs text-gray-600 max-w-[80px] truncate" title={rec.source_id ?? ''}>{rec.source_id ?? '—'}</td>
                  <td className="px-3 py-2 font-mono text-xs">{rec.transaction_date ?? '—'}</td>
                  <td className="px-3 py-2 font-mono text-xs font-semibold">{rec.currency ?? '—'}</td>
                  <td className="px-3 py-2 font-mono text-xs text-right tabular-nums">
                    {rec.amount != null ? rec.amount.toLocaleString('es-AR', { minimumFractionDigits: 2 }) : '—'}
                  </td>
                  <td className="px-3 py-2 font-mono text-xs">{rec.cost_type ?? '—'}</td>
                  <td className="px-3 py-2 font-mono text-xs">{rec.counterparty_role ?? '—'}</td>
                  <td className="px-3 py-2 text-xs text-gray-600 max-w-[140px] truncate" title={rec.counterparty_email ?? ''}>{rec.counterparty_email ?? '—'}</td>
                  <td className="px-3 py-2">
                    {rec.ai_trace ? (
                      <span className="inline-flex px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 text-xs font-semibold">IA</span>
                    ) : (
                      <span className="text-gray-300 text-xs">—</span>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    {rec.ai_trace && (
                      <button
                        onClick={() => toggle(rec.row_number)}
                        className="text-xs text-indigo-600 hover:underline whitespace-nowrap"
                      >
                        {isExpanded ? 'Ocultar' : 'Ver IA'}
                      </button>
                    )}
                  </td>
                </tr>
                {isExpanded && rec.ai_trace && (
                  <tr key={`${rec.row_number}-trace`} className="bg-purple-50/30">
                    <td colSpan={10} className="px-4 pb-3">
                      <AiTracePanel trace={rec.ai_trace} />
                    </td>
                  </tr>
                )}
              </>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
