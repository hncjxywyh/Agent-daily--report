import { useState, useEffect } from 'react'
import { useAppStore, TemplateInfo } from '../stores/appStore'
import { useApi } from '../hooks/useApi'
import styles from './TemplateSelector.module.css'

export function TemplateSelector() {
  const templates = useAppStore((s) => s.templates)
  const setTemplates = useAppStore((s) => s.setTemplates)
  const selectedTemplate = useAppStore((s) => s.selectedTemplate)
  const setSelectedTemplate = useAppStore((s) => s.setSelectedTemplate)
  const { loadTemplates, previewTemplate } = useApi()
  const [previewContent, setPreviewContent] = useState<string | null>(null)
  const [previewName, setPreviewName] = useState('')

  useEffect(() => {
    loadTemplates().then((data) => {
      if (data?.templates) {
        setTemplates(data.templates)
      }
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function handlePreview(tpl: TemplateInfo) {
    setPreviewName(`${tpl.icon} ${tpl.name}`)
    const content = await previewTemplate(tpl.id)
    if (content !== null) {
      setPreviewContent(content)
    }
  }

  return (
    <div className={styles.templateSection}>
      <label className={styles.templateLabel}>模板选择</label>
      <div className={styles.templateGrid}>
        {templates.map((tpl) => (
          <div
            key={tpl.id}
            className={`${styles.templateCard} ${
              selectedTemplate === tpl.id ? styles.templateCardSelected : ''
            }`}
            onClick={() => setSelectedTemplate(tpl.id)}
          >
            <span className={styles.templateIcon}>{tpl.icon}</span>
            <span className={styles.templateName}>{tpl.name}</span>
            <span className={styles.templateCategory}>{tpl.category}</span>
          </div>
        ))}
      </div>
      {selectedTemplate && (
        <button
          className={styles.previewButton}
          onClick={() => {
            const tpl = templates.find((t) => t.id === selectedTemplate)
            if (tpl) handlePreview(tpl)
          }}
        >
          预览当前模板效果
        </button>
      )}
      {previewContent !== null && (
        <div className={styles.previewModal} onClick={() => setPreviewContent(null)}>
          <div className={styles.previewContent} onClick={(e) => e.stopPropagation()}>
            <div className={styles.previewHeader}>
              <span className={styles.previewTitle}>{previewName} - 预览</span>
              <button className={styles.previewClose} onClick={() => setPreviewContent(null)}>
                关闭
              </button>
            </div>
            <div className={styles.previewBody}>{previewContent}</div>
          </div>
        </div>
      )}
    </div>
  )
}
