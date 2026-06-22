import { useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import styles from './Toast.module.css'

export function Toast() {
  const toastMessage = useAppStore((s) => s.toastMessage)
  const toastType = useAppStore((s) => s.toastType)
  const clearToast = useAppStore((s) => s.clearToast)

  useEffect(() => {
    if (toastMessage) {
      const timer = setTimeout(clearToast, 3000)
      return () => clearTimeout(timer)
    }
  }, [toastMessage, clearToast])

  if (!toastMessage) return null

  return (
    <div className={`${styles.toast} ${styles[toastType || 'info']}`}>
      {toastMessage}
    </div>
  )
}
