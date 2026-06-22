import axios from 'axios'
import { useAppStore } from '../stores/appStore'

function getApiBaseUrl(): string {
  const params = new URLSearchParams(window.location.search)
  const port = params.get('port') || '8000'
  return `http://127.0.0.1:${port}`
}

const apiClient = axios.create({
  baseURL: getApiBaseUrl(),
  timeout: 30000,
})

export interface CommitInfo {
  time: string
  message: string
  author: string
}

export interface ReportFile {
  name: string
  path: string
  mtime: number
  size: number
}

export interface ProviderInfo {
  default: string
  providers: string[]
}

export function useApi() {
  const showToast = useAppStore((s) => s.showToast)
  const setSettings = useAppStore((s) => s.setSettings)
  const setPreviewCommits = useAppStore((s) => s.setPreviewCommits)
  const setHistoryReports = useAppStore((s) => s.setHistoryReports)

  async function loadConfig() {
    try {
      const res = await apiClient.get('/api/config')
      setSettings(res.data)
      return res.data
    } catch (err: any) {
      showToast(`加载配置失败: ${err.message}`, 'error')
      return null
    }
  }

  async function saveConfig(config: Record<string, unknown>) {
    try {
      await apiClient.put('/api/config', config)
      showToast('配置已保存', 'success')
      await loadConfig()
    } catch (err: any) {
      showToast(`保存配置失败: ${err.message}`, 'error')
    }
  }

  async function loadProviders(): Promise<ProviderInfo | null> {
    try {
      const res = await apiClient.get('/api/providers')
      return res.data
    } catch (err: any) {
      showToast(`加载提供商列表失败: ${err.message}`, 'error')
      return null
    }
  }

  async function fetchCommits(repo: string, from: string, to: string) {
    try {
      const res = await apiClient.get('/api/commits', {
        params: { repo, from, to },
      })
      setPreviewCommits(res.data.commits)
      return res.data.commits as CommitInfo[]
    } catch (err: any) {
      const detail = err.response?.data?.detail || err.message
      showToast(`提取提交失败: ${detail}`, 'error')
      return null
    }
  }

  async function loadReports(dir?: string) {
    try {
      const res = await apiClient.get('/api/reports', {
        params: dir ? { dir } : undefined,
      })
      setHistoryReports(res.data.reports)
      return res.data.reports as ReportFile[]
    } catch (err: any) {
      showToast(`加载历史日报失败: ${err.message}`, 'error')
      return []
    }
  }

  async function loadReportContent(name: string, dir?: string) {
    try {
      const res = await apiClient.get(`/api/reports/${name}`, {
        params: dir ? { dir } : undefined,
      })
      return res.data.content as string
    } catch (err: any) {
      showToast(`读取日报失败: ${err.message}`, 'error')
      return null
    }
  }

  async function loadTemplates() {
    try {
      const res = await apiClient.get('/api/templates')
      return res.data
    } catch (err: any) {
      showToast(`加载模板列表失败: ${err.message}`, 'error')
      return null
    }
  }

  async function previewTemplate(templateId: string): Promise<string | null> {
    try {
      const res = await apiClient.get(`/api/templates/${templateId}/preview`)
      return res.data.content as string
    } catch (err: any) {
      showToast(`预览模板失败: ${err.message}`, 'error')
      return null
    }
  }

  return {
    apiClient,
    loadConfig,
    saveConfig,
    loadProviders,
    fetchCommits,
    loadReports,
    loadReportContent,
    loadTemplates,
    previewTemplate,
  }
}
