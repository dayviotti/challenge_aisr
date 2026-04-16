interface Props {
  label: string
  value: number | null | undefined
  color?: string
}

export default function MetricsCard({ label, value, color = 'text-gray-900' }: Props) {
  return (
    <div className="bg-white rounded-lg border border-gray-200 p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className={`text-2xl font-bold mt-1 ${color}`}>{value ?? '—'}</p>
    </div>
  )
}
