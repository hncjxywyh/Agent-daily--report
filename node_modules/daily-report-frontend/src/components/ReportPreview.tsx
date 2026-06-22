import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useAppStore } from '../stores/appStore'
import { useElectron } from '../hooks/useElectron'
import styles from './ResultPanel.module.css'

export function ReportPreview() {
  const reportContent = useAppStore((s) => s.reportContent)
  const reportPath = useAppStore((s) => s.reportPath)
  const showToast = useAppStore((s) => s.showToast)
  const { openInFolder } = useElectron()

  function handleCopy() {
    navigator.clipboard.writeText(reportContent)
    showToast('已复制到剪贴板', 'success')
  }

  async function handleOpenFolder() {
    if (reportPath) {
      await openInFolder(reportPath)
    }
  }

  function handleSaveAs() {
    const blob = new Blob([reportContent], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'daily-report.md'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <>
      <div className={styles.actionBar}>
        <button className={styles.actionBtn} onClick={handleCopy}>
          复制 Markdown
        </button>
        <button className={styles.actionBtn} onClick={handleSaveAs}>
          另存为
        </button>
        {reportPath && (
          <button className={styles.actionBtn} onClick={handleOpenFolder}>
            打开文件位置
          </button>
        )}
      </div>
      <div className={styles.reportContainer}>
        <div className={styles.markdown}>
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {reportContent}
          </ReactMarkdown>
        </div>
      </div>
    </>
  )
}
