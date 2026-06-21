import { useEffect, useRef } from 'react'
import { useAppStore } from '../stores/appStore'
import styles from './ResultPanel.module.css'

const STAGE_LABELS: Record<string, string> = {
  extracting: '提取 Git 提交',
  analyzing: 'AI 分析中',
  generating: '生成日报文件',
  done: '完成',
  error: '错误',
}

const STAGE_PROGRESS: Record<string, number> = {
  extracting: 33,
  analyzing: 66,
  generating: 100,
}

export function ProgressLog() {
  const stage = useAppStore((s) => s.stage)
  const logs = useAppStore((s) => s.logs)
  const logEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  const percent = stage === 'done' ? 100 : (STAGE_PROGRESS[stage] || 0)
  const stageLabel = STAGE_LABELS[stage] || stage

  return (
    <div className={styles.progressContainer}>
      <div className={styles.stageBar}>
        <span className={styles.stageLabel}>{stageLabel}</span>
        <div className={styles.progressBar}>
          <div
            className={styles.progressFill}
            style={{ width: `${percent}%` }}
          />
        </div>
      </div>
      <div className={styles.logBox}>
        {logs.map((log, i) => (
          <div
            key={i}
            className={`${styles.logLine} ${
              log.level === 'error'
                ? styles.logError
                : log.level === 'warning'
                ? styles.logWarning
                : styles.logInfo
            }`}
          >
            [{log.level.toUpperCase()}] {log.message}
          </div>
        ))}
        <div ref={logEndRef} />
      </div>
    </div>
  )
}
