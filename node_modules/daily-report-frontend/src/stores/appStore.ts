import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface LogEntry {
  level: string
  message: string
  timestamp: number
}

export interface ReportFile {
  name: string
  path: string
  mtime: number
  size: number
}

export interface CommitInfo {
  time: string
  message: string
  author: string
}

export interface AppConfig {
  ai?: Record<string, unknown>
  report?: Record<string, unknown>
  git?: Record<string, unknown>
}

export interface TemplateInfo {
  id: string
  name: string
  description: string
  category: string
  icon: string
  file: string
  color: string
}

interface AppState {
  repoPath: string | null
  recentRepos: string[]
  fromDate: string
  toDate: string
  provider: string
  selectedTemplate: string
  templates: TemplateInfo[]
  taskId: string | null
  isGenerating: boolean
  stage: string
  logs: LogEntry[]
  reportContent: string
  reportPath: string | null
  historyReports: ReportFile[]
  previewCommits: CommitInfo[] | null
  settings: AppConfig | null
  toastMessage: string | null
  toastType: 'success' | 'error' | 'info' | null

  setRepoPath: (path: string | null) => void
  addRecentRepo: (path: string) => void
  setFromDate: (date: string) => void
  setToDate: (date: string) => void
  setProvider: (provider: string) => void
  setSelectedTemplate: (template: string) => void
  setTemplates: (templates: TemplateInfo[]) => void
  setGenerating: (generating: boolean) => void
  setStage: (stage: string) => void
  addLog: (level: string, message: string) => void
  clearLogs: () => void
  setReportResult: (content: string, path: string | null) => void
  setHistoryReports: (reports: ReportFile[]) => void
  setPreviewCommits: (commits: CommitInfo[] | null) => void
  setSettings: (config: AppConfig | null) => void
  showToast: (message: string, type: 'success' | 'error' | 'info') => void
  clearToast: () => void
}

function todayStr(): string {
  return new Date().toISOString().split('T')[0]
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      repoPath: null,
      recentRepos: [],
      fromDate: todayStr(),
      toDate: todayStr(),
      provider: '',
      selectedTemplate: 'default',
      templates: [],

      taskId: null,
      isGenerating: false,
      stage: '',
      logs: [],

      reportContent: '',
      reportPath: null,

      historyReports: [],

      previewCommits: null,

      settings: null,

      toastMessage: null,
      toastType: null,

      setRepoPath: (path) => set({ repoPath: path }),
      addRecentRepo: (path) =>
        set((state) => ({
          recentRepos: [
            path,
            ...state.recentRepos.filter((r) => r !== path),
          ].slice(0, 10),
        })),
      setFromDate: (date) => set({ fromDate: date }),
      setToDate: (date) => set({ toDate: date }),
      setProvider: (provider) => set({ provider }),
      setSelectedTemplate: (template) => set({ selectedTemplate: template }),
      setTemplates: (templates) => set({ templates }),

      setGenerating: (generating) => set({ isGenerating: generating }),
      setStage: (stage) => set({ stage }),
      addLog: (level, message) =>
        set((state) => ({
          logs: [
            ...state.logs,
            { level, message, timestamp: Date.now() },
          ],
        })),
      clearLogs: () => set({ logs: [] }),
      setReportResult: (content, path) =>
        set({ reportContent: content, reportPath: path }),
      setHistoryReports: (reports) => set({ historyReports: reports }),
      setPreviewCommits: (commits) => set({ previewCommits: commits }),
      setSettings: (config) => set({ settings: config }),
      showToast: (message, type) =>
        set({ toastMessage: message, toastType: type }),
      clearToast: () => set({ toastMessage: null, toastType: null }),
    }),
    {
      name: 'dra-app-storage',
      partialize: (state) => ({
        recentRepos: state.recentRepos,
        fromDate: state.fromDate,
        toDate: state.toDate,
        provider: state.provider,
      }),
    }
  )
)
