import { useState } from 'react'
import { ConfigPanel } from './components/ConfigPanel'
import { ResultPanel } from './components/ResultPanel'
import { SettingsModal } from './components/SettingsModal'
import { Toast } from './components/Toast'
import styles from './App.module.css'

function App() {
  const [showSettings, setShowSettings] = useState(false)

  return (
    <div className={styles.app}>
      <header className={styles.header}>
        <span className={styles.title}>
          <span className={styles.titleEmoji}>🦕</span>
          Daily Report Agent
        </span>
        <button
          className={styles.settingsBtn}
          onClick={() => setShowSettings(true)}
        >
          设置
        </button>
      </header>
      <main className={styles.main}>
        <ConfigPanel />
        <ResultPanel />
      </main>
      {showSettings && <SettingsModal onClose={() => setShowSettings(false)} />}
      <Toast />
    </div>
  )
}

export default App
