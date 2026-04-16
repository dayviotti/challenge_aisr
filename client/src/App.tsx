import { Routes, Route, Navigate } from 'react-router-dom'
import JobsListPage from './pages/JobsListPage'
import JobDetailPage from './pages/JobDetailPage'

export default function App() {
  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 px-6 py-4">
        <a href="/" className="text-xl font-semibold text-gray-800">CSV Import Platform</a>
      </nav>
      <main className="max-w-6xl mx-auto px-6 py-8">
        <Routes>
          <Route path="/" element={<JobsListPage />} />
          <Route path="/jobs/:id" element={<JobDetailPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  )
}
