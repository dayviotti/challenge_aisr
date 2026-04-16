import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import StatusBadge from '../components/StatusBadge'

describe('StatusBadge', () => {
  it('renders PENDING status', () => {
    render(<StatusBadge status="PENDING" />)
    expect(screen.getByText('PENDING')).toBeInTheDocument()
  })

  it('renders COMPLETED status', () => {
    render(<StatusBadge status="COMPLETED" />)
    expect(screen.getByText('COMPLETED')).toBeInTheDocument()
  })

  it('renders FAILED status with red color', () => {
    const { container } = render(<StatusBadge status="FAILED" />)
    expect(container.firstChild).toHaveClass('bg-red-100')
  })

  it('renders RUNNING status with blue color', () => {
    const { container } = render(<StatusBadge status="RUNNING" />)
    expect(container.firstChild).toHaveClass('bg-blue-100')
  })
})
