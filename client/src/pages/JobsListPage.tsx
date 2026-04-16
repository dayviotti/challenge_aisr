import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { listJobs, createJob } from '../api/jobs'
import StatusBadge from '../components/StatusBadge'
import type { CsvType } from '../types'

const CSV_FILES: { type: CsvType; label: string; description: string }[] = [
  { type: 'clean', label: 'Clean CSV', description: 'All rows valid, ISO currencies, proper formats.' },
  { type: 'invalid', label: 'Invalid CSV', description: 'Missing fields, bad dates, negative amounts.' },
  { type: 'messy', label: 'Messy CSV', description: 'Ambiguous currencies and categories requiring AI resolution.' },
]

export default function JobsListPage() {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const [creating, setCreating] = useState<CsvType | null>(null)

  const { data: jobs, isLoading, isError } = useQuery({
    queryKey: ['jobs'],
    queryFn: listJobs,
    refetchInterval: 3000,
  })

  const mutation = useMutation({
    mutationFn: (csvType: CsvType) => createJob(csvType),
    onMutate: (csvType) => setCreating(csvType),
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ['jobs'] })
      setCreating(null)
      navigate(`/jobs/${data.job_id}`)
    },
    onError: () => setCreating(null),
  })

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">CSV Import Platform</h1>
        <p className="mt-1 text-gray-500">Select a dataset to create a processing job.</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {CSV_FILES.map(({ type, label, description }) => (
          <div key={type} className="bg-white rounded-xl border border-gray-200 p-6 flex flex-col gap-3 shadow-sm">
            <div>
              <span className="inline-block px-2 py-0.5 rounded bg-gray-100 text-gray-600 text-xs font-mono mb-2">{type}.csv</span>
              <h2 className="text-lg font-semibold text-gray-800">{label}</h2>
              <p className="text-sm text-gray-500 mt-1">{description}</p>
            </div>
            <button
              onClick={() => mutation.mutate(type)}
              disabled={creating !== null}
              className="mt-auto w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-medium py-2 rounded-lg transition"
            >
              {creating === type ? 'Creating…' : 'Run Job'}
            </button>
          </div>
        ))}
      </div>

      <div>
        <h2 className="text-lg font-semibold text-gray-800 mb-3">Recent Jobs</h2>
        {isLoading && <p className="text-gray-400 text-sm">Loading…</p>}
        {isError && <p className="text-red-500 text-sm">Failed to load jobs.</p>}
        {jobs && jobs.length === 0 && (
          <p className="text-gray-400 text-sm">No jobs yet. Run one above.</p>
        )}
        {jobs && jobs.length > 0 && (
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <table className="min-w-full divide-y divide-gray-100 text-sm">
              <thead className="bg-gray-50">
                <tr>
                  {['Job ID', 'CSV', 'Status', 'Total', 'Valid', 'Invalid', 'Warnings', 'Created'].map(h => (
                    <th key={h} className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-50">
                {jobs.map(job => (
                  <tr
                    key={job.job_id}
                    className="hover:bg-gray-50 cursor-pointer"
                    onClick={() => navigate(`/jobs/${job.job_id}`)}
                  >
                    <td className="px-4 py-3 font-mono text-xs text-gray-500">{job.job_id.slice(0, 8)}…</td>
                    <td className="px-4 py-3"><span className="font-mono text-xs bg-gray-100 px-1.5 py-0.5 rounded">{job.csv_type}</span></td>
                    <td className="px-4 py-3"><StatusBadge status={job.status} /></td>
                    <td className="px-4 py-3 text-gray-600">{job.total_records ?? '—'}</td>
                    <td className="px-4 py-3 text-green-600 font-medium">{job.valid_records ?? '—'}</td>
                    <td className="px-4 py-3 text-red-600 font-medium">{job.invalid_records ?? '—'}</td>
                    <td className="px-4 py-3 text-yellow-600 font-medium">{job.warning_records ?? '—'}</td>
                    <td className="px-4 py-3 text-gray-400 text-xs">{new Date(job.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
