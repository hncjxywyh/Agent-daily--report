declare global {
  interface Window {
    electronAPI?: {
      selectDirectory: () => Promise<string | null>
      openInFolder: (path: string) => Promise<void>
      platform: string
    }
  }
}

export function useElectron() {
  const isElectron = typeof window !== 'undefined' && !!window.electronAPI

  async function selectDirectory(): Promise<string | null> {
    if (window.electronAPI) {
      return await window.electronAPI.selectDirectory()
    }
    return null
  }

  async function openInFolder(path: string): Promise<void> {
    if (window.electronAPI) {
      await window.electronAPI.openInFolder(path)
    }
  }

  return { isElectron, selectDirectory, openInFolder }
}
