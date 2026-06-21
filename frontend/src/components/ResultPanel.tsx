import { useAppStore } from '../stores/appStore'
import { ProgressLog } from './ProgressLog'
import { ReportPreview } from './ReportPreview'
import { HistoryList } from './HistoryList'
import styles from './ResultPanel.module.css'

export function ResultPanel() {
  const isGenerating = useAppStore((s) => s.isGenerating)
  const stage = useAppStore((s) => s.stage)
  const reportContent = useAppStore((s) => s.reportContent)

  return (
    <div className={styles.panel}>
      {isGenerating && <ProgressLog />}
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
