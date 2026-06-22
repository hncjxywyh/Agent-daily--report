import { useAppStore } from '../stores/appStore'
import styles from './ConfigPanel.module.css'

function todayStr(): string {
  return new Date().toISOString().split('T')[0]
}

function daysAgoStr(n: number): string {
  const d = new Date()
  d.setDate(d.getDate() - n)
  return d.toISOString().split('T')[0]
}

export function DateRangePicker() {
  const fromDate = useAppStore((s) => s.fromDate)
  const toDate = useAppStore((s) => s.toDate)
  const setFromDate = useAppStore((s) => s.setFromDate)
  const setToDate = useAppStore((s) => s.setToDate)

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>日期范围</label>
      <div className={styles.dateRow}>
        <input
          className={styles.input}
          type="date"
          value={fromDate}
          onChange={(e) => setFromDate(e.target.value)}
        />
        <span>至</span>
        <input
          className={styles.input}
          type="date"
          value={toDate}
          onChange={(e) => setToDate(e.target.value)}
        />
      </div>
      <div className={styles.quickDates}>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(todayStr()); setToDate(todayStr()) }}
        >
          今天
        </button>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(daysAgoStr(1)); setToDate(daysAgoStr(1)) }}
        >
          昨天
        </button>
        <button
          className={styles.quickBtn}
          onClick={() => { setFromDate(daysAgoStr(7)); setToDate(todayStr()) }}
        >
          最近7天
        </button>
      </div>
    </div>
  )
}
