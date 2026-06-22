import { useState } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import { useWebSocket } from '../hooks/useWebSocket'
import { RepoSelector } from './RepoSelector'
import { DateRangePicker } from './DateRangePicker'
import { ProviderSelect } from './ProviderSelect'
import { CommitPreview } from './CommitPreview'
import { TemplateSelector } from './TemplateSelector'
import styles from './ConfigPanel.module.css'

export function ConfigPanel() {
  const repoPath = useAppStore((s) => s.repoPath)
  const fromDate = useAppStore((s) => s.fromDate)
  const toDate = useAppStore((s) => s.toDate)
  const provider = useAppStore((s) => s.provider)
  const selectedTemplate = useAppStore((s) => s.selectedTemplate)
  const isGenerating = useAppStore((s) => s.isGenerating)
  const clearLogs = useAppStore((s) => s.clearLogs)
  const { fetchCommits } = useApi()
  const { generate } = useWebSocket()
  const [isDryRunning, setIsDryRunning] = useState(false)

  async function handleDryRun() {
    if (!repoPath) return
    setIsDryRunning(true)
    await fetchCommits(repoPath, fromDate, toDate)
    setIsDryRunning(false)
  }

  function handleGenerate() {
    if (!repoPath) return
    clearLogs()
    generate({
      repo: repoPath,
      from_date: fromDate,
      to_date: toDate,
      provider: provider || undefined,
      template: selectedTemplate,
    })
  }

  return (
    <div className={styles.panel}>
      <h2 className={styles.panelTitle}>日报生成配置</h2>
      <RepoSelector />
      <DateRangePicker />
      <ProviderSelect />
      <TemplateSelector />
      <button
        className={styles.dryRunBtn}
        onClick={handleDryRun}
        disabled={!repoPath || isDryRunning}
      >
        {isDryRunning ? '提取中...' : '预览提交'}
      </button>
      <CommitPreview />
      <button
        className={styles.generateBtn}
        onClick={handleGenerate}
        disabled={!repoPath || isGenerating}
      >
        {isGenerating ? '生成中...' : '生成日报'}
      </button>
    </div>
  )
}
