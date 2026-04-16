import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import ErrorsTable from '../components/ErrorsTable'
import type { RowError } from '../types'

const mockErrors: RowError[] = [
  { row_number: 3, field: 'email', code: 'INVALID_FORMAT', message: 'Not a valid email', severity: 'ERROR', original_value: 'bad-email', resolved_value: null, resolution_method: null },
  { row_number: 5, field: 'currency', code: 'UNMAPPABLE_VALUE', message: 'LLM resolved as UNKNOWN', severity: 'WARNING', original_value: 'pesos', resolved_value: 'ARS', resolution_method: 'LLM' },
]

describe('ErrorsTable', () => {
  it('shows empty state when no errors', () => {
    render(<ErrorsTable errors={[]} />)
    expect(screen.getByText(/no errors/i)).toBeInTheDocument()
  })

  it('renders error rows', () => {
    render(<ErrorsTable errors={mockErrors} />)
    expect(screen.getByText('email')).toBeInTheDocument()
    expect(screen.getByText('Not a valid email')).toBeInTheDocument()
  })

  it('shows row numbers', () => {
    render(<ErrorsTable errors={mockErrors} />)
    expect(screen.getByText('3')).toBeInTheDocument()
    expect(screen.getByText('5')).toBeInTheDocument()
  })

  it('shows severity badges', () => {
    render(<ErrorsTable errors={mockErrors} />)
    expect(screen.getByText('ERROR')).toBeInTheDocument()
    expect(screen.getByText('WARNING')).toBeInTheDocument()
  })
})
