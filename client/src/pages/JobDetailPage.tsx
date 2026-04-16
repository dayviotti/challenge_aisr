import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getJob, getJobErrors, getJobRecords } from '../api/jobs'
import StatusBadge from '../components/StatusBadge'
import MetricsCard from '../components/MetricsCard'
import ErrorsTable from '../components/ErrorsTable'
import RecordsTable from '../components/RecordsTable'
import Collapsible from '../components/Collapsible'

export default function JobDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: job, isLoading: jobLoading, isError: jobError } = useQuery({
    queryKey: ['job', id],
    queryFn: () => getJob(id!),
    refetchInterval: (q) => {
      const status = q.state.data?.status
      return status === 'PENDING' || status === 'RUNNING' ? 2000 : false
    },
    enabled: Boolean(id),
  })

  const isDone = job?.status === 'COMPLETED' || job?.status === 'FAILED'

  const { data: errors, isLoading: errorsLoading } = useQuery({
    queryKey: ['job-errors', id],
    queryFn: () => getJobErrors(id!),
    enabled: Boolean(id) && isDone,
  })

  const { data: records, isLoading: recordsLoading } = useQuery({
    queryKey: ['job-records', id],
    queryFn: () => getJobRecords(id!),
    enabled: Boolean(id) && isDone,
  })

  if (jobLoading) return <p className="text-gray-400">Loading job…</p>
  if (jobError || !job) return (
    <div>
      <p className="text-red-500">Job not found.</p>
      <button onClick={() => navigate('/')} className="mt-4 text-indigo-600 underline text-sm">Back to jobs</button>
    </div>
  )

  const aiCount = records?.filter(r => r.ai_trace).length ?? 0
  const errorCount = errors?.length ?? 0

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/')} className="text-indigo-600 hover:underline text-sm">← Back</button>
        <h1 className="text-xl font-bold text-gray-800">Job Detail</h1>
        <StatusBadge status={job.status} />
      </div>

      <div className="bg-white rounded-xl border border-gray-200 p-4 text-sm text-gray-500 font-mono">
        <span className="text-gray-400">ID:</span> {job.job_id} &nbsp;|&nbsp;
        <span className="text-gray-400">CSV:</span> {job.csv_type} &nbsp;|&nbsp;
        {job.duration_ms != null && <><span className="text-gray-400">Duration:</span> {job.duration_ms}ms</>}
      </div>

      {(job.status === 'PENDING' || job.status === 'RUNNING') && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-blue-700 text-sm animate-pulse">
          Processing in progress… auto-refreshing.
        </div>
      )}

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricsCard label="Total Records" value={job.total_records} />
        <MetricsCard label="Valid" value={job.valid_records} color="text-green-600" />
        <MetricsCard label="Invalid" value={job.invalid_records} color="text-red-600" />
        <MetricsCard label="Warnings" value={job.warning_records} color="text-yellow-600" />
      </div>

      {isDone && (
        <Collapsible
          title="Registros normalizados"
          badge={
            <div className="flex items-center gap-2">
              {records && (
                <span className="inline-flex px-2 py-0.5 rounded-full bg-gray-200 text-gray-600 text-xs font-medium">
                  {records.length} filas
                </span>
              )}
              {aiCount > 0 && (
                <span className="inline-flex px-2 py-0.5 rounded-full bg-purple-100 text-purple-700 text-xs font-semibold">
                  {aiCount} con IA
                </span>
              )}
              <a
                href={`/jobs/${id}/download`}
                download
                onClick={e => e.stopPropagation()}
                className="inline-flex items-center gap-1 px-3 py-1 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium rounded-lg transition"
              >
                Descargar CSV
              </a>
            </div>
          }
          defaultOpen={false}
        >
          {recordsLoading && <p className="text-gray-400 text-sm">Loading…</p>}
          {records && <RecordsTable records={records} />}
        </Collapsible>
      )}

      {isDone && (
        <Collapsible
          title="Errores y correcciones"
          badge={
            errorCount > 0
              ? <span className="inline-flex px-2 py-0.5 rounded-full bg-red-100 text-red-700 text-xs font-semibold">{errorCount}</span>
              : <span className="inline-flex px-2 py-0.5 rounded-full bg-green-100 text-green-700 text-xs font-semibold">sin errores</span>
          }
          defaultOpen={false}
        >
          {errorsLoading && <p className="text-gray-400 text-sm">Loading…</p>}
          {errors && <ErrorsTable errors={errors} />}
          {!errors && !errorsLoading && <ErrorsTable errors={[]} />}
        </Collapsible>
      )}
    </div>
  )
}
