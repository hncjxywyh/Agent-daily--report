import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { ConfigPanel } from '../components/ConfigPanel'

vi.mock('../hooks/useApi', () => ({
  useApi: () => ({
    fetchCommits: vi.fn().mockResolvedValue([]),
    loadProviders: vi.fn().mockResolvedValue({ default: 'deepseek', providers: ['deepseek', 'openai'] }),
    loadConfig: vi.fn(),
    saveConfig: vi.fn(),
    loadReports: vi.fn(),
    loadReportContent: vi.fn(),
  }),
}))

vi.mock('../hooks/useWebSocket', () => ({
  useWebSocket: () => ({
    generate: vi.fn(),
    cancel: vi.fn(),
  }),
}))

vi.mock('../hooks/useElectron', () => ({
  useElectron: () => ({
    isElectron: false,
    selectDirectory: vi.fn(),
    openInFolder: vi.fn(),
  }),
}))

describe('ConfigPanel', () => {
  it('renders panel title', () => {
    render(<ConfigPanel />)
    expect(screen.getByText('日报生成配置')).toBeInTheDocument()
  })

  it('disables generate button when no repo path', () => {
    render(<ConfigPanel />)
    const generateBtn = screen.getByText('生成日报')
    expect(generateBtn).toBeDisabled()
  })

  it('disables dry-run button when no repo path', () => {
    render(<ConfigPanel />)
    const dryRunBtn = screen.getByText('预览提交')
    expect(dryRunBtn).toBeDisabled()
  })

  it('renders date range inputs', () => {
    render(<ConfigPanel />)
    expect(screen.getByText('日期范围')).toBeInTheDocument()
  })
})
