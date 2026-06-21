# Electron GUI 设计文档

- **日期**: 2026-06-21
- **状态**: 已批准
- **范围**: 为现有 Daily Report Agent CLI 工具添加 Electron 桌面 GUI

## 1. 概述

### 1.1 目标

为现有的 Python CLI 工具（Daily Report Agent）添加 Electron 桌面图形界面，使其成为一个可视化的个人单机工具。用户无需命令行操作即可选择仓库、设定日期范围、选择 AI 提供商、生成并预览日报。

### 1.2 使用场景

- 个人单机工具，仅本地使用
- 配置文件可通过 UI 设置面板编辑并写回 `config.yaml`
- 无需分发给非技术用户，不包含安装向导和自动更新

### 1.3 约束

- 不改动现有 `src/` 核心（Engine、CLI、providers 等）
- 复用现有 `Engine` API，仅新增 FastAPI 服务层封装
- 现有 161 个测试不受影响

## 2. 架构

### 2.1 进程模型

```
Electron 主进程
  ├── app.whenReady → spawn `python -m src.server` (FastAPI + uvicorn)
  ├── 读取 Python stdout 中的 SERVER_PORT=<port>
  ├── 创建 BrowserWindow → loadURL(frontend?port=<api_port>)
  ├── preload.js 暴露 IPC: selectDirectory, openInFolder
  └── app.on('quit') → kill Python 子进程

React (渲染进程)
  ├── REST 调用 http://127.0.0.1:<port>/api/*
  └── WebSocket ws://127.0.0.1:<port>/ws/progress/{task_id}
```

### 2.2 通信方案

- **REST**: 配置读写、提交预览、触发生成、历史日报列表等
- **WebSocket**: 生成过程中的进度/日志实时推送（双向，支持取消）
- **Electron IPC**: 系统文件夹选择器（纯前端→主进程，不经 FastAPI）

### 2.3 端口分配

- FastAPI 绑定 `127.0.0.1:0`（系统分配空闲端口）
- Python 启动后输出 `SERVER_PORT=<port>` 到 stdout
- Electron 主进程读取端口号，通过 query string 传递给前端
- 开发模式 Vite 固定 5173 端口

## 3. 项目结构

```
Agent-daily- report/
├── src/                          # 现有 Python 后端（不动）
│   ├── cli.py, engine.py ...     # 现有核心
│   └── server.py                 # 【新增】FastAPI 服务入口
├── electron/                     # 【新增】Electron 应用
│   ├── main.js                   # 主进程：管理窗口 + Python 子进程
│   ├── preload.js                # 预加载脚本（安全桥接）
│   ├── package.json              # Electron 依赖
│   └── assets/
│       └── icon.png              # 应用图标
├── frontend/                     # 【新增】React 前端
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── src/
│   │   ├── main.tsx              # React 入口
│   │   ├── App.tsx               # 根组件 + 布局
│   │   ├── components/
│   │   │   ├── ConfigPanel.tsx   # 左栏：仓库/日期/提供商表单
│   │   │   ├── ReportPreview.tsx # 右栏上：Markdown 预览
│   │   │   ├── HistoryList.tsx   # 右栏下：历史日报列表
│   │   │   ├── ProgressLog.tsx   # 生成进度 + 日志流
│   │   │   └── SettingsModal.tsx # 设置弹窗
│   │   ├── hooks/
│   │   │   ├── useWebSocket.ts   # WebSocket 连接管理
│   │   │   └── useApi.ts         # REST API 封装
│   │   └── stores/
│   │       └── appStore.ts       # Zustand 全局状态
│   └── tsconfig.json
├── config/                       # 现有
├── tests/                        # 现有 + 新增
│   ├── test_server.py            # API 端点测试
│   └── test_server_websocket.py  # WS 进度推送测试
└── package.json                  # 【新增】根级 npm workspace
```

## 4. 技术栈

| 层 | 技术 | 用途 |
|----|------|------|
| 桌面壳 | Electron ^31 | 窗口管理、进程管理 |
| 前端框架 | React ^18 | UI 组件 |
| 构建工具 | Vite ^5 | 开发服务器 + 生产构建 |
| 状态管理 | Zustand ^4 | 轻量全局状态 |
| Markdown 渲染 | react-markdown + remark-gfm | 日报预览 |
| 日期选择 | react-datepicker | from/to 日期选择 |
| 后端服务 | FastAPI + uvicorn | 本地 HTTP + WS 服务 |
| 实时通信 | WebSocket | 生成进度推送 |

## 5. 后端 API 设计

### 5.1 新增文件：`src/server.py`

封装现有 `Engine` 为 HTTP + WebSocket 服务，不改动 Engine 本身。

### 5.2 REST API

| 方法 | 路径 | 功能 | 请求体/参数 | 响应 |
|------|------|------|-------------|------|
| `GET` | `/api/health` | 健康检查 | - | `{ "status": "ok" }` |
| `GET` | `/api/config` | 读取当前配置 | - | `{ ai: {...}, report: {...}, git: {...} }` |
| `PUT` | `/api/config` | 更新配置（写回 yaml） | `{ ai: {...}, report: {...} }` | `{ "status": "saved" }` |
| `GET` | `/api/providers` | 列出可用提供商 | - | `{ default: "deepseek", providers: [...] }` |
| `GET` | `/api/commits` | Dry-run 提取提交 | `?repo=...&from=...&to=...` | `{ commits: [{time, message, author}] }` |
| `POST` | `/api/generate` | 触发生成日报 | `{ repo, from, to, provider?, output? }` | `{ task_id }` |
| `DELETE` | `/api/generate/{task_id}` | 取消生成 | - | `{ "status": "cancelled" }` |
| `GET` | `/api/reports` | 列出历史日报 | `?dir=./reports` | `{ reports: [{name, path, mtime, size}] }` |
| `GET` | `/api/reports/{name}` | 读取指定日报内容（仅文件名，后端用 `os.path.basename` 防护路径穿越） | - | `{ name, content }` |

### 5.3 WebSocket：`/ws/progress/{task_id}`

客户端连接后实时接收进度消息：

```json
// 阶段进度
{ "type": "stage", "stage": "extracting", "message": "正在提取 Git 提交记录..." }

// 日志流
{ "type": "log", "level": "info", "message": "Found 15 commits" }

// 进度百分比（可选，AI 阶段无法精确）
{ "type": "progress", "current": 2, "total": 3, "percent": 66 }

// 成功完成
{ "type": "done", "report_path": "./reports/daily-report-2026-06-21.md", "content": "# 工作日报\n..." }

// 错误
{ "type": "error", "message": "API key invalid" }
```

### 5.4 异步任务管理

现有 `Engine.generate_report` 是同步阻塞调用，需用 `asyncio.to_thread()` 包裹，避免阻塞事件循环。

```python
# src/server.py 核心结构
import asyncio
from fastapi import FastAPI, WebSocket
from .engine import Engine

app = FastAPI()
tasks: dict[str, asyncio.Task] = {}

@app.post("/api/generate")
async def generate(req: GenerateRequest):
    task_id = str(uuid4())
    task = asyncio.create_task(_run_generation(task_id, req))
    tasks[task_id] = task
    return {"task_id": task_id}

async def _run_generation(task_id, req):
    # 在线程池中运行同步的 Engine.generate_report
    # 通过 logger handler 向 WS 推送进度
    ...
```

进度推送通过给 `logger` 动态挂载一个 handler，将日志消息转发到对应 `task_id` 的 WebSocket 连接。

### 5.5 文件夹选择器

Electron 原生文件对话框在主进程中，FastAPI 无法直接调用。采用前端直连 Electron 方案：
- React → `window.electronAPI.selectDirectory()` → preload.js 暴露的 IPC → 主进程 `dialog.showOpenDialog`
- 这条路径不经过 FastAPI，纯前端到 Electron

## 6. 前端架构

### 6.1 全局状态（Zustand）

```typescript
interface AppState {
  // 配置
  repoPath: string | null
  recentRepos: string[]           // 最近用过的仓库（localStorage 持久化）
  fromDate: string                // YYYY-MM-DD
  toDate: string
  provider: string
  // 生成状态
  taskId: string | null
  isGenerating: boolean
  stage: string                   // extracting | analyzing | generating | done | error
  logs: LogEntry[]
  // 结果
  reportContent: string           // Markdown 原文
  reportPath: string | null
  // 历史
  historyReports: ReportFile[]
  // 设置
  settings: AppConfig | null
  // actions...
}
```

### 6.2 组件树与布局

```
App.tsx
├── Header                        # 标题栏 + 设置按钮
├── main (flex row, 填满剩余高度)
│   ├── ConfigPanel (左侧, 360px 固定宽)
│   │   ├── RepoSelector          # 输入框 + "浏览"按钮 + 最近仓库下拉
│   │   ├── DateRangePicker       # 两个 datepicker + 快捷按钮(今天/昨天/近7天)
│   │   ├── ProviderSelect        # 下拉框(从 /api/providers 加载)
│   │   ├── DryRunButton          # "预览提交" → 调 /api/commits
│   │   ├── CommitPreview         # 展开显示匹配到的 commit 列表(时间+message)
│   │   └── GenerateButton        # "生成日报" → 调 /api/generate + 连 WS
│   └── ResultPanel (右侧, flex-1)
│       ├── ProgressLog           # 生成中显示进度条 + 日志流；完成后隐藏
│       ├── ReportPreview         # react-markdown 渲染日报
│       │   └── ActionBar         # "复制Markdown" + "打开文件位置" + "另存为"
│       └── HistoryList           # 底部折叠区: 历史日报列表，点击切换预览
└── SettingsModal (弹窗)
    ├── AIProviderSettings        # 每个提供商的 API Key / Model / 温度
    ├── OutputSettings            # 输出目录 / 文件名模式
    └── GitSettings               # 默认分支 / max_commits / include_merge
```

### 6.3 关键交互流程

**生成日报流程：**
1. 用户点击"生成日报"
2. ConfigPanel 调 `POST /api/generate`，拿到 `task_id`
3. `useWebSocket(task_id)` 建立 WS 连接
4. 接收 `stage` 消息 → 更新 ProgressLog 顶部状态条
5. 接收 `log` 消息 → 追加到日志流（自动滚动到底部）
6. 接收 `done` 消息 → 设置 `reportContent`，切换到预览视图，刷新历史列表
7. 接收 `error` 消息 → 显示错误提示，保留日志供排查

**Dry-run 流程：**
1. 用户选好仓库+日期 → 点"预览提交"
2. `GET /api/commits?repo=...&from=...&to=...`
3. CommitPreview 展开显示 commit 列表（时间 | message | author）
4. 用户确认后点"生成日报"

**历史日报浏览：**
1. 应用启动 / 生成完成后 → `GET /api/reports` → 填充 HistoryList
2. 点击某条 → `GET /api/reports/{name}` → ReportPreview 切换内容

### 6.4 Electron 主进程职责

```javascript
// electron/main.js
// 1. 启动 Python FastAPI 子进程，读取端口
// 2. 创建 BrowserWindow (1200x800, minWidth 900)
// 3. 注入 preload.js，暴露 selectDirectory IPC
// 4. 开发模式: loadURL('http://localhost:5173?port=<api_port>')
//    生产模式: loadFile('frontend/dist/index.html') + 通过 query 传 port
// 5. app.on('quit') → 终止 Python 子进程
```

### 6.5 preload.js 安全桥接

```javascript
const { contextBridge, ipcRenderer } = require('electron')

contextBridge.exposeInMainWorld('electronAPI', {
  selectDirectory: () => ipcRenderer.invoke('dialog:selectDirectory'),
  openInFolder: (path) => ipcRenderer.invoke('shell:openInFolder', path),
  platform: process.platform
})
```

### 6.6 样式方案

- **CSS Modules**：每个组件独立 `.module.css`，避免全局污染
- **配色**：浅色主题为主（#ffffff 背景、#f5f5f5 侧栏），参考 VS Code 布局
- **响应式**：窗口最小宽度 900px，左栏固定 360px，右栏自适应

## 7. 错误处理

### 7.1 后端（FastAPI）

| 错误类型 | HTTP 状态码 | 处理方式 |
|----------|-------------|----------|
| 仓库路径不存在/非 Git 仓库 | 400 | 复用 `validate_repo_path`，返回 `{ error, detail }` |
| 配置文件缺失/格式错误 | 400 | `validate_config` 返回，写回前端提示 |
| API Key 无效（401） | 500 → WS error | 捕获 `AuthenticationError`，推送 `{ type: "error", code: "auth" }` |
| 频率限制（429） | 500 → WS error | 捕获 `RateLimitError`，推送提示重试 |
| 网络超时 | 500 → WS error | 捕获 `NetworkError`，推送检查网络 |
| AI 响应解析失败 | 500 → WS error | 捕获 `ResponseParseError`，附带原始响应片段 |
| 未知异常 | 500 → WS error | 推送 `sanitize_error_message(e)`，不泄露敏感信息 |

### 7.2 前端

- REST 请求统一在 `useApi` hook 中 try/catch，非 2xx 响应提取 `error` 字段，通过 toast 提示
- WebSocket `onerror` / `onclose`（非正常关闭）时，若任务仍在进行中，标记为失败并提示"连接中断"
- 生成过程中的错误保留日志流，用户可查看上下文

### 7.3 Electron 进程级

- Python 子进程崩溃 → 主进程检测到 exit code ≠ 0 → 弹窗提示"后端服务异常"并提供"重启"按钮
- Python 子进程未在 5 秒内输出端口 → 超时提示"启动失败，请检查 Python 环境"

## 8. 测试策略

| 层 | 测试范围 | 工具 |
|----|----------|------|
| **后端 API** | `src/server.py` 各端点、WS 消息格式、错误码 | pytest + httpx.AsyncClient |
| **前端组件** | ConfigPanel 表单校验、ProgressLog 消息渲染、HistoryList 加载 | Vitest + React Testing Library |
| **集成** | 生成流程端到端（mock Engine）、配置读写闭环 | Vitest + MSW (Mock Service Worker) |
| **现有 Python** | 161 个现有测试不受影响，新增 server 测试 | pytest（现有） |

**新增测试文件：**

```
tests/test_server.py              # API 端点测试
tests/test_server_websocket.py    # WS 进度推送测试
frontend/src/__tests__/           # 组件测试
  ├── ConfigPanel.test.tsx
  ├── ProgressLog.test.tsx
  └── ReportPreview.test.tsx
```

## 9. 打包与分发

### 9.1 开发环境启动

```bash
npm run dev
# → 并行启动: Vite dev server + FastAPI + Electron
```

### 9.2 生产构建

```bash
npm run build
# → cd frontend && npm run build  (Vite 构建到 dist/)
```

### 9.3 启动应用（日常使用）

```bash
npm start
# → Electron 主进程 spawn Python 子进程 → 加载 frontend/dist/index.html
```

### 9.4 Python 打包（后续可选）

- 用 PyInstaller 将 `src/` 打包成单可执行文件，用户无需装 Python
- 本次设计不包含此步，留作后续优化

## 10. 依赖清单

### 10.1 根 `package.json`（新增）

```json
{
  "name": "daily-report-agent-desktop",
  "private": true,
  "workspaces": ["electron", "frontend"],
  "scripts": {
    "dev": "concurrently \"npm:dev:frontend\" \"npm:dev:backend\" \"npm:dev:electron\"",
    "dev:frontend": "cd frontend && npm run dev",
    "dev:backend": "python -m src.server --dev",
    "dev:electron": "wait-on http://localhost:5173 && electron electron/main.js --dev",
    "build": "cd frontend && npm run build",
    "start": "electron electron/main.js"
  }
}
```

### 10.2 `requirements.txt` 追加

```
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
```

### 10.3 `frontend/package.json` 核心 deps

```
react, react-dom, react-markdown, remark-gfm,
react-datepicker, zustand, axios
```

### 10.4 `electron/package.json` 核心 deps

```
electron, concurrently, wait-on
```

## 11. 功能清单

| # | 功能 | 说明 |
|---|------|------|
| 1 | 仓库路径选择 | 文件夹选择器，记忆最近用过的仓库 |
| 2 | 日期范围选择 | 日历组件选 from/to，快捷按钮"今天/昨天/最近7天" |
| 3 | 提供商切换 | 下拉选 openai/claude/deepseek |
| 4 | Dry-run 预览提交 | 生成前先列出匹配到的 commits |
| 5 | 日报 Markdown 预览 | 右侧实时渲染生成的 Markdown |
| 6 | 导出/复制日报 | 下载 .md 文件或复制到剪贴板 |
| 7 | 历史日报列表 | 列出 `./reports` 下已生成的日报，点击可查看 |
| 8 | 设置面板 | API Key、默认提供商、输出目录等 |
| 9 | 生成进度展示 | 进度条/日志流（提交提取中 → AI 分析中 → 生成中） |
