import type { RowError } from '../types'

const SEVERITY_COLOR: Record<string, string> = {
  ERROR: 'text-red-700 bg-red-50 border-red-200',
  WARNING: 'text-yellow-700 bg-yellow-50 border-yellow-200',
}

const METHOD_BADGE: Record<string, string> = {
  LLM: 'bg-purple-100 text-purple-700',
  FALLBACK: 'bg-orange-100 text-orange-700',
}

const METHOD_LABEL: Record<string, string> = {
  LLM: 'IA',
  FALLBACK: 'fallback',
}

export default function ErrorsTable({ errors }: { errors: RowError[] }) {
  if (errors.length === 0) {
    return <p className="text-gray-500 text-sm">No errors recorded.</p>
  }

  return (
    <div className="overflow-x-auto rounded-lg border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200 text-sm">
        <thead className="bg-gray-50">
          <tr>
            {['Fila', 'Campo', 'Severidad', 'Valor original', 'Valor corregido', 'Método', 'Mensaje'].map(h => (
              <th key={h} className="px-3 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-100">
          {errors.map((e, i) => (
            <tr key={i} className={e.severity === 'ERROR' ? 'bg-red-50/30' : 'bg-yellow-50/20'}>
              <td className="px-3 py-2 font-mono text-xs text-gray-500">{e.row_number}</td>
              <td className="px-3 py-2 font-mono text-xs font-medium">{e.field}</td>
              <td className="px-3 py-2">
                <span className={`inline-flex px-2 py-0.5 rounded text-xs font-semibold border ${SEVERITY_COLOR[e.severity] ?? ''}`}>
                  {e.severity}
                </span>
              </td>
              <td className="px-3 py-2 font-mono text-xs text-gray-600">
                {e.original_value != null ? (
                  <span className="bg-gray-100 px-1 rounded">{e.original_value || <em className="text-gray-400">vacío</em>}</span>
                ) : '—'}
              </td>
              <td className="px-3 py-2 font-mono text-xs">
                {e.resolved_value != null ? (
                  <span className="bg-green-100 text-green-800 px-1 rounded font-semibold">{e.resolved_value}</span>
                ) : '—'}
              </td>
              <td className="px-3 py-2">
                {e.resolution_method ? (
                  <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${METHOD_BADGE[e.resolution_method] ?? ''}`}>
                    {METHOD_LABEL[e.resolution_method] ?? e.resolution_method}
                  </span>
                ) : '—'}
              </td>
              <td className="px-3 py-2 text-gray-600 text-xs max-w-xs" title={e.message}>{e.message}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
