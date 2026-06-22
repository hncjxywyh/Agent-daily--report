import { useAppStore } from '../stores/appStore'
import { ProgressLog } from './ProgressLog'
import { ReportPreview } from './ReportPreview'
import { HistoryList } from './HistoryList'
import styles from './ResultPanel.module.css'

export function ResultPanel() {
  const isGenerating = useAppStore((s) => s.isGenerating)
  const stage = useAppStore((s) => s.stage)
  const reportContent = useAppStore((s) => s.reportContent)

  // During streaming (analyzing stage with content), show both progress and live preview
  const isStreaming = isGenerating && stage === 'analyzing' && reportContent.length > 0

  return (
    <div className={styles.panel}>
      {isGenerating && <ProgressLog />}
      {isStreaming && (
        <div className={styles.reportContainer}>
          <div className={styles.streamingHint}>
            ✨ AI 正在生成日报内容...
          </div>
          <div className={styles.markdown}>
            <pre className={styles.streamingPre}>{reportContent}</pre>
          </div>
        </div>
      )}
      {!isGenerating && reportContent && <ReportPreview />}
      {!isGenerating && !reportContent && stage !== 'error' && (
        <div className={styles.emptyState}>
          填写左侧配置并点击"生成日报"
        </div>
      )}
      <HistoryList />
    </div>
  )
}
