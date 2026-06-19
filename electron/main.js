const { app, BrowserWindow, Tray, Menu, nativeImage, ipcMain, shell } = require('electron')
const path   = require('path')
const { spawn, execSync } = require('child_process')
const http   = require('http')
const os     = require('os')

let mainWindow = null
let tray       = null
let pyServer   = null
const GUI_PORT = 5556

// ── Start Python backend ───────────────────────────────────────────────────────
function startPython() {
  const corePath = path.join(__dirname, '..', 'server_core.py')
  const py = process.platform === 'win32' ? 'python' : 'python3'

  pyServer = spawn(py, [corePath], {
    stdio: ['ignore', 'pipe', 'pipe'],
    windowsHide: true,
  })

  pyServer.stdout.on('data', d => console.log('[PY]', d.toString().trim()))
  pyServer.stderr.on('data', d => console.error('[PY ERR]', d.toString().trim()))
  pyServer.on('exit', code => {
    console.log('[PY] exited with', code)
    // Auto-restart after 3s
    setTimeout(startPython, 3000)
  })
}

// ── Wait for backend to be ready ──────────────────────────────────────────────
function waitForBackend(cb, retries = 20) {
  http.get(`http://127.0.0.1:${GUI_PORT}/ping`, res => {
    let d = ''
    res.on('data', c => d += c)
    res.on('end', () => cb())
  }).on('error', () => {
    if (retries > 0) setTimeout(() => waitForBackend(cb, retries - 1), 500)
    else cb()  // open anyway
  })
}

// ── Create main window ────────────────────────────────────────────────────────
function createWindow() {
  mainWindow = new BrowserWindow({
    width:  1280,
    height: 820,
    minWidth:  900,
    minHeight: 600,
    frame: false,           // custom title bar
    transparent: false,
    backgroundColor: '#0a0a0f',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
    icon: path.join(__dirname, 'assets', 'icon.png'),
    show: false,
  })

  mainWindow.loadFile(path.join(__dirname, 'src', 'index.html'))

  mainWindow.once('ready-to-show', () => mainWindow.show())

  mainWindow.on('close', e => {
    e.preventDefault()
    mainWindow.hide()   // minimize to tray
  })
}

// ── System tray ───────────────────────────────────────────────────────────────
function createTray() {
  const iconPath = path.join(__dirname, 'assets', 'tray.png')
  tray = new Tray(nativeImage.createFromPath(iconPath).resize({ width: 16, height: 16 }))
  tray.setToolTip('NEXUS — IP Tracker')
  tray.on('click', () => {
    mainWindow.isVisible() ? mainWindow.hide() : mainWindow.show()
  })
  tray.setContextMenu(Menu.buildFromTemplate([
    { label: 'Open NEXUS',    click: () => mainWindow.show() },
    { label: 'Hide',          click: () => mainWindow.hide() },
    { type: 'separator' },
    { label: 'Quit NEXUS',    click: () => { pyServer?.kill(); app.exit(0) } },
  ]))
}

// ── IPC: window controls ──────────────────────────────────────────────────────
ipcMain.on('win-close',    () => mainWindow.hide())
ipcMain.on('win-minimize', () => mainWindow.minimize())
ipcMain.on('win-maximize', () => mainWindow.isMaximized() ? mainWindow.unmaximize() : mainWindow.maximize())
ipcMain.on('open-logs',    () => shell.openPath(path.join(__dirname, '..', 'nexus.log')))

// ── App lifecycle ─────────────────────────────────────────────────────────────
app.whenReady().then(() => {
  startPython()
  createTray()
  waitForBackend(() => {
    createWindow()
  })
})

app.on('window-all-closed', e => e.preventDefault())
app.on('before-quit', () => { pyServer?.kill() })
