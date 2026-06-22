import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ReportPreview } from '../components/ReportPreview'
import { useAppStore } from '../stores/appStore'

vi.mock('../hooks/useElectron', () => ({
  useElectron: () => ({
    isElectron: false,
    selectDirectory: vi.fn(),
    openInFolder: vi.fn(),
  }),
}))

describe('ReportPreview', () => {
  it('renders markdown content', () => {
    useAppStore.setState({
      reportContent: '# Test Report\n\nThis is a test.',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.getByText('Test Report')).toBeInTheDocument()
    expect(screen.getByText('This is a test.')).toBeInTheDocument()
  })

  it('renders action buttons', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.getByText('复制 Markdown')).toBeInTheDocument()
    expect(screen.getByText('另存为')).toBeInTheDocument()
  })

  it('shows open folder button when reportPath exists', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: '/tmp/report.md',
    })
    render(<ReportPreview />)
    expect(screen.getByText('打开文件位置')).toBeInTheDocument()
  })

  it('does not show open folder button when no reportPath', () => {
    useAppStore.setState({
      reportContent: '# Report',
      reportPath: null,
    })
    render(<ReportPreview />)
    expect(screen.queryByText('打开文件位置')).not.toBeInTheDocument()
  })
})
