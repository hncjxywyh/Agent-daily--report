import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ProgressLog } from '../components/ProgressLog'
import { useAppStore } from '../stores/appStore'

describe('ProgressLog', () => {
  it('renders stage label', () => {
    useAppStore.setState({ stage: 'extracting', logs: [] })
    render(<ProgressLog />)
    expect(screen.getByText('提取 Git 提交')).toBeInTheDocument()
  })

  it('renders log messages', () => {
    useAppStore.setState({
      stage: 'analyzing',
      logs: [
        { level: 'info', message: 'Found 15 commits', timestamp: Date.now() },
        { level: 'warning', message: 'No API key set', timestamp: Date.now() },
      ],
    })
    render(<ProgressLog />)
    expect(screen.getByText('[INFO] Found 15 commits')).toBeInTheDocument()
    expect(screen.getByText('[WARNING] No API key set')).toBeInTheDocument()
  })

  it('shows 100% progress when done', () => {
    useAppStore.setState({ stage: 'done', logs: [] })
    const { container } = render(<ProgressLog />)
    const fill = container.querySelector('[class*="progressFill"]')
    expect(fill).toHaveStyle('width: 100%')
  })
})
