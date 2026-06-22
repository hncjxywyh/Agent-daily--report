import { useState, useEffect } from 'react'
import { useApi } from '../hooks/useApi'
import styles from './SettingsModal.module.css'

interface SettingsModalProps {
  onClose: () => void
}

export function SettingsModal({ onClose }: SettingsModalProps) {
  const { loadConfig, saveConfig } = useApi()
  const [localConfig, setLocalConfig] = useState<Record<string, unknown>>({})

  useEffect(() => {
    loadConfig().then((config) => {
      if (config) setLocalConfig(config)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function handleSave() {
    saveConfig(localConfig)
    onClose()
  }

  function updateProvider(providerName: string, field: string, value: string) {
    const ai = (localConfig.ai || {}) as Record<string, unknown>
    const providers = (ai.providers || {}) as Record<string, Record<string, string>>
    providers[providerName] = { ...providers[providerName], [field]: value }
    setLocalConfig({
      ...localConfig,
      ai: { ...ai, providers },
    })
  }

  function updateReport(field: string, value: string) {
    const report = (localConfig.report || {}) as Record<string, string>
    setLocalConfig({
      ...localConfig,
      report: { ...report, [field]: value },
    })
  }

  const aiConfig = (localConfig.ai || {}) as Record<string, unknown>
  const providers = (aiConfig.providers || {}) as Record<string, Record<string, string>>
  const reportConfig = (localConfig.report || {}) as Record<string, string>

  return (
    <div className={styles.overlay} onClick={onClose}>
      <div className={styles.modal} onClick={(e) => e.stopPropagation()}>
        <h2 className={styles.title}>设置</h2>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>AI 提供商配置</h3>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>默认提供商</label>
            <select
              className={styles.fieldInput}
              value={(aiConfig.default_provider as string) || 'deepseek'}
              onChange={(e) =>
                setLocalConfig({
                  ...localConfig,
                  ai: { ...aiConfig, default_provider: e.target.value },
                })
              }
            >
              {Object.keys(providers).map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </div>

          {Object.entries(providers).map(([name, config]) => (
            <div key={name} style={{ marginTop: '16px' }}>
              <h4 style={{ fontSize: '13px', color: '#666', marginBottom: '8px' }}>
                {name}
              </h4>
              <div className={styles.field}>
                <label className={styles.fieldLabel}>API Key</label>
                <input
                  className={styles.fieldInput}
                  type="password"
                  value={config.api_key || ''}
                  onChange={(e) => updateProvider(name, 'api_key', e.target.value)}
                  placeholder="Enter API key"
                />
              </div>
              <div className={styles.field}>
                <label className={styles.fieldLabel}>Model</label>
                <input
                  className={styles.fieldInput}
                  type="text"
                  value={config.model || ''}
                  onChange={(e) => updateProvider(name, 'model', e.target.value)}
                />
              </div>
            </div>
          ))}
        </div>

        <div className={styles.section}>
          <h3 className={styles.sectionTitle}>报告输出配置</h3>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>输出目录</label>
            <input
              className={styles.fieldInput}
              type="text"
              value={reportConfig.output_dir || './reports'}
              onChange={(e) => updateReport('output_dir', e.target.value)}
            />
          </div>
          <div className={styles.field}>
            <label className={styles.fieldLabel}>文件名模式</label>
            <input
              className={styles.fieldInput}
              type="text"
              value={reportConfig.filename_pattern || 'daily-report-{date}.md'}
              onChange={(e) => updateReport('filename_pattern', e.target.value)}
            />
          </div>
        </div>

        <div className={styles.actions}>
          <button className={`${styles.btn} ${styles.btnCancel}`} onClick={onClose}>
            取消
          </button>
          <button className={`${styles.btn} ${styles.btnSave}`} onClick={handleSave}>
            保存
          </button>
        </div>
      </div>
    </div>
  )
}
