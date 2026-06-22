import { useState, useEffect } from 'react'
import { useAppStore } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './ConfigPanel.module.css'

export function ProviderSelect() {
  const provider = useAppStore((s) => s.provider)
  const setProvider = useAppStore((s) => s.setProvider)
  const [providers, setProviders] = useState<string[]>([])
  const { loadProviders } = useApi()

  useEffect(() => {
    loadProviders().then((info) => {
      if (info) {
        setProviders(info.providers)
        if (!provider && info.default) {
          setProvider(info.default)
        }
      }
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>AI 提供商</label>
      <select
        className={styles.input}
        value={provider}
        onChange={(e) => setProvider(e.target.value)}
      >
        {providers.map((p) => (
          <option key={p} value={p}>{p}</option>
        ))}
      </select>
    </div>
  )
}
