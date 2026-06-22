import { useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './ResultPanel.module.css'

export function HistoryList() {
  const historyReports = useAppStore((s) => s.historyReports)
  const setReportResult = useAppStore((s) => s.setReportResult)
  const stage = useAppStore((s) => s.stage)
  const { loadReports, loadReportContent } = useApi()

  // Load on mount
  useEffect(() => {
    loadReports()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Reload when generation completes
  useEffect(() => {
    if (stage === 'done') {
      loadReports()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stage])

  async function handleClick(name: string) {
    const content = await loadReportContent(name)
    if (content !== null) {
      setReportResult(content, null)
    }
  }

  if (historyReports.length === 0) return null

  return (
    <div className={styles.historyContainer}>
      <h3 className={styles.historyTitle}>历史日报</h3>
      {historyReports.map((r) => (
        <div
          key={r.name}
          className={styles.historyItem}
          onClick={() => handleClick(r.name)}
        >
          <span className={styles.historyName}>{r.name}</span>
          <span className={styles.historyDate}>
            {new Date(r.mtime * 1000).toLocaleString()}
          </span>
        </div>
      ))}
    </div>
  )
}
