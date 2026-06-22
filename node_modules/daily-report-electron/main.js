const { app, BrowserWindow, dialog, shell, ipcMain } = require('electron')
const { spawn } = require('child_process')
const path = require('path')

const isDev = process.env.ELECTRON_IS_DEV === '1'

let mainWindow = null
let pythonProcess = null
let serverPort = null

function startPythonServer() {
  return new Promise((resolve, reject) => {
    const pythonCommand = process.env.PYTHON_CMD || 'python'
    pythonProcess = spawn(pythonCommand, ['-m', 'src.server'], {
      cwd: process.cwd(),
      env: { ...process.env },
    })

    let resolved = false

    pythonProcess.stdout.on('data', (data) => {
      const text = data.toString()
      console.log('[python]', text.trim())
      const match = text.match(/SERVER_PORT=(\d+)/)
      if (match && !resolved) {
        resolved = true
        serverPort = match[1]
        resolve(serverPort)
      }
    })

    pythonProcess.stderr.on('data', (data) => {
      console.error('[python-err]', data.toString().trim())
    })

    pythonProcess.on('error', (err) => {
      if (!resolved) {
        resolved = true
        reject(new Error(`Failed to start Python: ${err.message}`))
      }
    })

    pythonProcess.on('exit', (code) => {
      console.log(`Python process exited with code ${code}`)
      if (!resolved) {
        resolved = true
        reject(new Error(`Python exited early with code ${code}`))
      }
    })

    // Timeout: if no port in 10 seconds, fail
    setTimeout(() => {
      if (!resolved) {
        resolved = true
        reject(new Error('Timeout: Python server did not start within 10s'))
      }
    }, 10000)
  })
}

function createWindow(port) {
  mainWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    minWidth: 900,
    minHeight: 600,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  })

  if (isDev) {
    mainWindow.loadURL(`http://localhost:5173?port=${port}`)
    mainWindow.webContents.openDevTools()
  } else {
    const distPath = path.join(__dirname, '..', 'frontend', 'dist', 'index.html')
    mainWindow.loadFile(distPath, { query: { port } })
  }

  mainWindow.on('closed', () => {
    mainWindow = null
  })
}

// IPC handlers
ipcMain.handle('dialog:selectDirectory', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openDirectory'],
  })
  if (result.canceled || result.filePaths.length === 0) {
    return null
  }
  return result.filePaths[0]
})

ipcMain.handle('shell:openInFolder', async (event, filePath) => {
  shell.showItemInFolder(filePath)
})

app.whenReady().then(async () => {
  try {
    const port = await startPythonServer()
    console.log(`Python server started on port ${port}`)
    createWindow(port)
  } catch (err) {
    dialog.showErrorBox(
      'Backend Error',
      `Failed to start Python backend:\n${err.message}\n\nPlease ensure Python is installed and dependencies are installed (pip install -r requirements.txt)`
    )
    app.quit()
  }
})

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    app.quit()
  }
})

app.on('activate', () => {
  if (BrowserWindow.getAllWindows().length === 0 && serverPort) {
    createWindow(serverPort)
  }
})

app.on('before-quit', () => {
  if (pythonProcess) {
    try {
      pythonProcess.kill()
    } catch (e) {
      console.error('Failed to kill Python process:', e)
    }
  }
})
