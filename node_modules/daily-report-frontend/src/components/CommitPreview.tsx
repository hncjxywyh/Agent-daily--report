import { useAppStore } from '../stores/appStore'
import styles from './ConfigPanel.module.css'

export function CommitPreview() {
  const commits = useAppStore((s) => s.previewCommits)

  if (!commits) return null

  return (
    <div className={styles.commitPreview}>
      {commits.length === 0 ? (
        <p style={{ color: '#888', fontSize: '13px' }}>未找到提交记录</p>
      ) : (
        commits.map((c, i) => (
          <div key={i} className={styles.commitItem}>
            <span className={styles.commitTime}>{c.time}</span>
            <span className={styles.commitMsg}>{c.message}</span>
          </div>
        ))
      )}
    </div>
  )
}
