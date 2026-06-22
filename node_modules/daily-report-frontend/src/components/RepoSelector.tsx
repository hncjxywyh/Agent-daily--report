import { useAppStore } from '../stores/appStore'
import { useElectron } from '../hooks/useElectron'
import styles from './ConfigPanel.module.css'

export function RepoSelector() {
  const repoPath = useAppStore((s) => s.repoPath)
  const setRepoPath = useAppStore((s) => s.setRepoPath)
  const recentRepos = useAppStore((s) => s.recentRepos)
  const addRecentRepo = useAppStore((s) => s.addRecentRepo)
  const { selectDirectory } = useElectron()

  async function handleBrowse() {
    const dir = await selectDirectory()
    if (dir) {
      setRepoPath(dir)
      addRecentRepo(dir)
    }
  }

  function handleInputChange(e: React.ChangeEvent<HTMLInputElement>) {
    setRepoPath(e.target.value || null)
  }

  function handleSelectRecent(e: React.ChangeEvent<HTMLSelectElement>) {
    if (e.target.value) {
      setRepoPath(e.target.value)
    }
  }

  return (
    <div className={styles.formGroup}>
      <label className={styles.label}>Git 仓库路径</label>
      <div className={styles.repoRow}>
        <input
          className={styles.input}
          type="text"
          value={repoPath || ''}
          onChange={handleInputChange}
          placeholder="/path/to/your/repo"
        />
        <button className={styles.browseBtn} onClick={handleBrowse}>
          浏览
        </button>
      </div>
      {recentRepos.length > 0 && (
        <select
          className={styles.input}
          value=""
          onChange={handleSelectRecent}
        >
          <option value="">最近使用...</option>
          {recentRepos.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      )}
    </div>
  )
}
