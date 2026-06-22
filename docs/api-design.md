# Daily Report Agent - RESTful API 接口设计

> 基于现有代码架构分析，为可视化前端提供后端 API 接口规范。

## 基础约定

- **Base URL**: `http://localhost:8000/api/v1`
- **Content-Type**: `application/json`（除文件上传/下载外）
- **时间格式**: ISO 8601（`2026-06-19T10:30:00+08:00`）
- **日期格式**: `YYYY-MM-DD`
- **字符编码**: UTF-8

### 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": { ... }
}
```

### 统一错误格式

```json
{
  "code": 40001,
  "message": "参数验证失败: repo_path 不能为空",
  "data": null
}
```

### 错误码定义

| 错误码 | HTTP Status | 说明 |
|--------|-------------|------|
| 0 | 200 | 成功 |
| 40001 | 400 | 参数验证失败 |
| 40401 | 404 | 资源不存在（报告/模板/配置项） |
| 50001 | 500 | Git 仓库访问失败 |
| 50002 | 500 | AI API 调用失败 |
| 50003 | 500 | 配置文件读写失败 |
| 50004 | 500 | 模板渲染失败 |
| 50005 | 500 | 未知内部错误 |

---

## 一、报告生成 API

### 1.1 生成日报

生成日报是核心功能。现有 `Engine.generate_report()` 是同步阻塞式的，API 层需封装为异步任务模式，避免长请求超时。

**方案：采用异步任务模式** -- 提交任务后立即返回任务 ID，前端通过轮询或 WebSocket 获取进度和结果。

#### POST /reports/generate

提交日报生成任务。

**请求体:**

```json
{
  "repo_path": "D:/projects/my-repo",
  "from_date": "2026-06-19",
  "to_date": "2026-06-19",
  "provider": "deepseek",
  "template": "default",
  "output_dir": "./reports"
}
```

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `repo_path` | string | 是 | - | Git 仓库绝对路径，对应 CLI `--repo` |
| `from_date` | string | 否 | 当天 `00:00` | 开始日期 `YYYY-MM-DD`，对应 CLI `--from` |
| `to_date` | string | 否 | 当前时间 | 结束日期 `YYYY-MM-DD`，对应 CLI `--to` |
| `provider` | string | 否 | 配置默认值 | AI 提供商，对应 CLI `--provider`，可选值 `openai`/`claude`/`deepseek` |
| `template` | string | 否 | `"default"` | 模板名称（不含 `.md.j2` 后缀），对应配置 `report.template` |
| `output_dir` | string | 否 | 配置默认值 | 输出目录，对应配置 `report.output_dir` |

**成功响应 (202 Accepted):**

```json
{
  "code": 0,
  "message": "日报生成任务已提交",
  "data": {
    "task_id": "task_a1b2c3d4",
    "status": "pending",
    "created_at": "2026-06-19T10:30:00+08:00"
  }
}
```

**错误响应:**

```json
// 仓库路径不存在或不是 Git 仓库
{
  "code": 50001,
  "message": "不是有效的 Git 仓库: /path/to/repo",
  "data": null
}

// 日期格式错误
{
  "code": 40001,
  "message": "参数验证失败: from_date 格式应为 YYYY-MM-DD",
  "data": null
}

// 起止日期逻辑错误
{
  "code": 40001,
  "message": "参数验证失败: 开始日期不能晚于结束日期",
  "data": null
}

// AI 提供商不支持
{
  "code": 40001,
  "message": "不支持的 AI 提供商: xxx。支持: [openai, claude, deepseek]",
  "data": null
}
```

**对应现有代码映射:**
- 参数验证 -> `cli.py:parse_args()` + `cli.py:parse_date()`
- 任务提交 -> `Engine.__init__()` + 异步调度
- 实际执行 -> `Engine.generate_report()`

---

### 1.2 查询生成任务状态

#### GET /reports/tasks/{task_id}

查询指定任务的执行状态和进度。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `task_id` | string | 任务 ID |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": "task_a1b2c3d4",
    "status": "processing",
    "progress": {
      "step": "ai_processing",
      "step_label": "AI 正在分析提交记录...",
      "percent": 60
    },
    "params": {
      "repo_path": "D:/projects/my-repo",
      "from_date": "2026-06-19",
      "to_date": "2026-06-19",
      "provider": "deepseek"
    },
    "created_at": "2026-06-19T10:30:00+08:00",
    "started_at": "2026-06-19T10:30:01+08:00",
    "completed_at": null,
    "result": null,
    "error": null
  }
}
```

**任务完成时的响应:**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": "task_a1b2c3d4",
    "status": "completed",
    "progress": {
      "step": "done",
      "step_label": "日报生成完成",
      "percent": 100
    },
    "params": { ... },
    "created_at": "2026-06-19T10:30:00+08:00",
    "started_at": "2026-06-19T10:30:01+08:00",
    "completed_at": "2026-06-19T10:30:15+08:00",
    "result": {
      "report_id": "rpt_20260619_103015",
      "file_path": "./reports/daily-report-20260619_103015.md",
      "commit_count": 12,
      "provider_used": "deepseek"
    },
    "error": null
  }
}
```

**任务失败时的响应:**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": "task_a1b2c3d4",
    "status": "failed",
    "progress": {
      "step": "ai_processing",
      "step_label": "AI 处理失败",
      "percent": 60
    },
    "params": { ... },
    "created_at": "2026-06-19T10:30:00+08:00",
    "started_at": "2026-06-19T10:30:01+08:00",
    "completed_at": "2026-06-19T10:30:08+08:00",
    "result": null,
    "error": {
      "code": 50002,
      "message": "AI API 调用失败: Connection timeout"
    }
  }
}
```

**`status` 枚举值:**

| 值 | 说明 |
|----|------|
| `pending` | 等待执行 |
| `processing` | 执行中 |
| `completed` | 已完成 |
| `failed` | 失败 |

**`progress.step` 枚举值:**

| 值 | 说明 | 对应代码位置 |
|----|------|-------------|
| `extracting_commits` | 正在提取 Git 提交记录 | `engine.py:54` |
| `ai_processing` | AI 正在分析和生成 | `engine.py:70` |
| `generating_report` | 正在渲染报告 | `engine.py:74` |
| `done` | 完成 | `engine.py:77` |

---

### 1.3 同步生成日报（快速模式）

对于提交数量少的场景，提供同步接口，直接返回结果。

#### POST /reports/generate/sync

同步生成日报，适用于提交数较少（< 20 条）的场景，超时时间为 60 秒。

**请求体:** 同 `POST /reports/generate`

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "日报生成成功",
  "data": {
    "report_id": "rpt_20260619_103015",
    "file_path": "./reports/daily-report-20260619_103015.md",
    "content": "# 工作日报\n\n**日期：** 2026-06-19\n...",
    "report_data": {
      "overview": "今日完成了用户认证模块的开发...",
      "details": [
        {
          "time": "10:30",
          "content": "实现了 JWT token 验证逻辑\n- 修改了 auth.py\n- 新增 middleware.py",
          "files": []
        }
      ],
      "plans": ["完成单元测试", "代码审查"]
    },
    "commit_count": 12,
    "provider_used": "deepseek",
    "generated_at": "2026-06-19T10:30:15+08:00"
  }
}
```

**超时响应 (408 Request Timeout):**

```json
{
  "code": 40801,
  "message": "日报生成超时，请使用异步接口 POST /reports/generate",
  "data": null
}
```

---

### 1.4 预览 Git 提交记录

在生成日报前，让用户先查看将要分析的提交记录。对应现有 `GitExtractor.extract_commits()`。

#### POST /reports/preview-commits

**请求体:**

```json
{
  "repo_path": "D:/projects/my-repo",
  "from_date": "2026-06-19",
  "to_date": "2026-06-19"
}
```

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `repo_path` | string | 是 | - | Git 仓库绝对路径 |
| `from_date` | string | 否 | 当天 `00:00` | 开始日期 |
| `to_date` | string | 否 | 当前时间 | 结束日期 |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "repo_path": "D:/projects/my-repo",
    "from_date": "2026-06-19T00:00:00+08:00",
    "to_date": "2026-06-19T23:59:59+08:00",
    "commit_count": 12,
    "total_insertions": 356,
    "total_deletions": 89,
    "commits": [
      {
        "hash": "a1b2c3d4e5f6...",
        "short_hash": "a1b2c3d",
        "author": "kedong",
        "email": "kedong@example.com",
        "message": "feat: add user authentication module",
        "timestamp": "2026-06-19T10:30:00+08:00",
        "files": [
          "src/auth.py",
          "src/middleware.py",
          "tests/test_auth.py"
        ],
        "insertions": 120,
        "deletions": 15
      }
    ]
  }
}
```

**字段说明:**

| 字段 | 类型 | 说明 | 对应 CommitInfo 字段 |
|------|------|------|---------------------|
| `hash` | string | 完整 commit hash | `CommitInfo.hash` |
| `short_hash` | string | 短 hash（前 7 位） | 新增，前端展示用 |
| `author` | string | 作者名 | `CommitInfo.author` |
| `email` | string | 作者邮箱 | `CommitInfo.email` |
| `message` | string | 提交信息 | `CommitInfo.message` |
| `timestamp` | string (ISO 8601) | 提交时间 | `CommitInfo.timestamp`（序列化） |
| `files` | string[] | 变更文件列表 | `CommitInfo.files` |
| `insertions` | int | 新增行数 | `CommitInfo.insertions` |
| `deletions` | int | 删除行数 | `CommitInfo.deletions` |

**错误响应:**

```json
{
  "code": 50001,
  "message": "不是有效的 Git 仓库: /path/to/repo",
  "data": null
}
```

---

## 二、历史报告查询 API

现有系统将报告输出为 `.md` 文件到指定目录，没有报告索引。API 层需要扫描输出目录来提供查询能力。

### 2.1 获取报告列表

#### GET /reports

**查询参数:**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `page` | int | 否 | 1 | 页码，从 1 开始 |
| `page_size` | int | 否 | 20 | 每页数量，最大 100 |
| `from_date` | string | 否 | - | 筛选：报告日期起始（从文件名解析） |
| `to_date` | string | 否 | - | 筛选：报告日期结束 |
| `sort_by` | string | 否 | `"created_at"` | 排序字段，可选 `created_at`/`date` |
| `order` | string | 否 | `"desc"` | 排序方向，`asc`/`desc` |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 45,
    "page": 1,
    "page_size": 20,
    "reports": [
      {
        "report_id": "rpt_20260619_103015",
        "date": "2026-06-19",
        "file_path": "./reports/daily-report-20260619_103015.md",
        "file_size": 2048,
        "created_at": "2026-06-19T10:30:15+08:00"
      },
      {
        "report_id": "rpt_20260618_173302",
        "date": "2026-06-18",
        "file_path": "./reports/daily-report-20260618_173302.md",
        "file_size": 1856,
        "created_at": "2026-06-18T17:33:02+08:00"
      }
    ]
  }
}
```

**`report_id` 生成规则:** 从文件名 `daily-report-{YYYYMMDD}_{HHmmss}.md` 提取，格式化为 `rpt_{YYYYMMDD}_{HHmmss}`。

---

### 2.2 获取报告详情

#### GET /reports/{report_id}

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `report_id` | string | 报告 ID |

**查询参数:**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `format` | string | 否 | `"json"` | 响应格式，可选 `json`/`markdown` |

**`format=json` 响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "report_id": "rpt_20260619_103015",
    "date": "2026-06-19",
    "file_path": "./reports/daily-report-20260619_103015.md",
    "file_size": 2048,
    "created_at": "2026-06-19T10:30:15+08:00",
    "content": "# 工作日报\n\n**日期：** 2026-06-19\n...",
    "metadata": {
      "generated_at": "2026-06-19T10:30:15+08:00",
      "provider_used": "deepseek",
      "commit_count": 12
    }
  }
}
```

**`format=markdown` 响应 (200 OK):**

直接返回 Markdown 文件内容，`Content-Type: text/markdown; charset=utf-8`，`Content-Disposition: inline`。

**错误响应:**

```json
{
  "code": 40401,
  "message": "报告不存在: rpt_xxx",
  "data": null
}
```

---

### 2.3 下载报告文件

#### GET /reports/{report_id}/download

**路径参数:** 同 2.2

**响应:** `Content-Type: text/markdown; charset=utf-8`，`Content-Disposition: attachment; filename="daily-report-20260619_103015.md"`

---

### 2.4 删除报告

#### DELETE /reports/{report_id}

**路径参数:** 同 2.2

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "报告已删除",
  "data": {
    "report_id": "rpt_20260619_103015"
  }
}
```

**错误响应:**

```json
{
  "code": 40401,
  "message": "报告不存在: rpt_xxx",
  "data": null
}
```

---

## 三、配置管理 API

对应现有 `ConfigManager` 类（`src/utils/config_manager.py`）。现有实现只读不写，API 层需要扩展写入能力。

### 3.1 获取全部配置

#### GET /config

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "ai": {
      "default_provider": "deepseek",
      "providers": {
        "openai": {
          "model": "gpt-3.5-turbo",
          "temperature": 0.7,
          "max_tokens": 2000,
          "has_api_key": true
        },
        "claude": {
          "model": "claude-3-sonnet-20240229",
          "temperature": 0.7,
          "max_tokens": 2000,
          "has_api_key": true
        },
        "deepseek": {
          "model": "deepseek-chat",
          "temperature": 0.7,
          "max_tokens": 2000,
          "has_api_key": true
        }
      }
    },
    "report": {
      "template": "default",
      "output_dir": "./reports",
      "filename_pattern": "daily-report-{date}.md",
      "date_format": "%Y-%m-%d"
    },
    "git": {
      "default_branch": "main",
      "include_merge_commits": false,
      "max_commits": 100
    },
    "logging": {
      "level": "INFO",
      "file": "./logs/daily-report.log"
    }
  }
}
```

**安全说明:** `api_key` 字段不返回实际值，仅返回 `has_api_key: true/false` 标识是否已配置。对应配置中的 `${OPENAI_API_KEY}` 等环境变量引用。

---

### 3.2 获取指定配置项

#### GET /config/{key}

使用点号路径访问嵌套配置，对应 `ConfigManager.get(key)`。

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `key` | string | 点号分隔的配置路径，如 `ai.default_provider`、`report.output_dir` |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "key": "ai.default_provider",
    "value": "deepseek"
  }
}
```

**错误响应:**

```json
{
  "code": 40401,
  "message": "配置项不存在: ai.nonexistent",
  "data": null
}
```

---

### 3.3 更新配置

#### PUT /config/{key}

**路径参数:** 同 3.2

**请求体:**

```json
{
  "value": "claude"
}
```

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "配置已更新",
  "data": {
    "key": "ai.default_provider",
    "old_value": "deepseek",
    "new_value": "claude"
  }
}
```

**可更新的配置项白名单:**

| 配置路径 | 值类型 | 约束 |
|----------|--------|------|
| `ai.default_provider` | string | 必须是 `openai`/`claude`/`deepseek` 之一 |
| `ai.providers.{name}.model` | string | 非空字符串 |
| `ai.providers.{name}.temperature` | float | 0.0 ~ 2.0 |
| `ai.providers.{name}.max_tokens` | int | 1 ~ 100000 |
| `report.template` | string | 必须是已有模板名 |
| `report.output_dir` | string | 有效目录路径 |
| `report.filename_pattern` | string | 必须包含 `{date}` 占位符 |
| `git.default_branch` | string | 非空字符串 |
| `git.include_merge_commits` | boolean | true/false |
| `git.max_commits` | int | 1 ~ 10000 |
| `logging.level` | string | `DEBUG`/`INFO`/`WARNING`/`ERROR` |

**不允许更新的配置项:**

| 配置路径 | 原因 |
|----------|------|
| `ai.providers.*.api_key` | 安全敏感，通过环境变量管理 |
| `ai.providers` | 不允许整个 providers 节点替换 |

**错误响应:**

```json
// 配置项不在白名单中
{
  "code": 40001,
  "message": "不允许修改该配置项: ai.providers",
  "data": null
}

// 值类型不匹配
{
  "code": 40001,
  "message": "参数验证失败: temperature 必须是 0.0 ~ 2.0 之间的浮点数",
  "data": null
}
```

**持久化:** 修改写入 `config/config.yaml` 文件，对应 `ConfigManager` 需要新增 `set()` 和 `_save_config()` 方法。

---

### 3.4 批量更新配置

#### PATCH /config

**请求体:**

```json
{
  "updates": [
    { "key": "ai.default_provider", "value": "claude" },
    { "key": "report.output_dir", "value": "./my-reports" },
    { "key": "git.max_commits", "value": 200 }
  ]
}
```

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "配置已批量更新",
  "data": {
    "updated": [
      { "key": "ai.default_provider", "old_value": "deepseek", "new_value": "claude" },
      { "key": "report.output_dir", "old_value": "./reports", "new_value": "./my-reports" },
      { "key": "git.max_commits", "old_value": 100, "new_value": 200 }
    ],
    "failed": []
  }
}
```

**部分失败响应 (200 OK):**

```json
{
  "code": 0,
  "message": "部分配置更新失败",
  "data": {
    "updated": [
      { "key": "ai.default_provider", "old_value": "deepseek", "new_value": "claude" }
    ],
    "failed": [
      { "key": "invalid.key", "error": "配置项不存在: invalid.key" }
    ]
  }
}
```

---

## 四、AI 提供商管理 API

对应现有 `AIProcessor._create_provider()` 中的 providers 字典（`src/processors/ai_processor.py:51-55`）和 `BaseProvider` 接口（`src/providers/base.py`）。

### 4.1 获取可用提供商列表

#### GET /providers

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "default_provider": "deepseek",
    "providers": [
      {
        "name": "openai",
        "display_name": "OpenAI",
        "default_model": "gpt-3.5-turbo",
        "configured_model": "gpt-3.5-turbo",
        "has_api_key": true,
        "is_available": true,
        "config": {
          "model": "gpt-3.5-turbo",
          "temperature": 0.7,
          "max_tokens": 2000
        }
      },
      {
        "name": "claude",
        "display_name": "Claude (Anthropic)",
        "default_model": "claude-3-sonnet-20240229",
        "configured_model": "claude-3-sonnet-20240229",
        "has_api_key": true,
        "is_available": true,
        "config": {
          "model": "claude-3-sonnet-20240229",
          "temperature": 0.7,
          "max_tokens": 2000
        }
      },
      {
        "name": "deepseek",
        "display_name": "DeepSeek",
        "default_model": "deepseek-chat",
        "configured_model": "deepseek-chat",
        "has_api_key": true,
        "is_available": true,
        "config": {
          "model": "deepseek-chat",
          "temperature": 0.7,
          "max_tokens": 2000
        }
      }
    ]
  }
}
```

**字段说明:**

| 字段 | 类型 | 说明 |
|------|------|------|
| `name` | string | 提供商标识，对应 CLI `--provider` 参数 |
| `display_name` | string | 前端展示名称 |
| `default_model` | string | Provider 默认模型，对应 `BaseProvider.get_default_model()` |
| `configured_model` | string | 用户配置的模型，来自 `config.yaml` |
| `has_api_key` | boolean | 是否已配置 API Key（环境变量是否已设置） |
| `is_available` | boolean | 是否可用（`has_api_key` 为 true 且配置完整） |
| `config` | object | 当前配置（不含 `api_key`） |

**`display_name` 映射规则（对应 `_create_provider` 的字典）:**

```python
PROVIDER_DISPLAY_NAMES = {
    "openai": "OpenAI",
    "claude": "Claude (Anthropic)",
    "deepseek": "DeepSeek"
}
```

---

### 4.2 获取单个提供商详情

#### GET /providers/{name}

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | 提供商名称 (`openai`/`claude`/`deepseek`) |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "name": "deepseek",
    "display_name": "DeepSeek",
    "default_model": "deepseek-chat",
    "configured_model": "deepseek-chat",
    "has_api_key": true,
    "is_available": true,
    "config": {
      "model": "deepseek-chat",
      "temperature": 0.7,
      "max_tokens": 2000,
      "base_url": "https://api.deepseek.com"
    }
  }
}
```

**错误响应:**

```json
{
  "code": 40401,
  "message": "AI 提供商不存在: xxx",
  "data": null
}
```

---

### 4.3 测试提供商连接

#### POST /providers/{name}/test

测试指定提供商的 API 连通性。发送一条简单消息验证 API Key 和网络是否正常。

**路径参数:** 同 4.2

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "连接测试成功",
  "data": {
    "name": "deepseek",
    "model": "deepseek-chat",
    "latency_ms": 1230,
    "test_response": "Hello! How can I help you today?"
  }
}
```

**失败响应 (200 OK):**

```json
{
  "code": 0,
  "message": "连接测试完成",
  "data": {
    "name": "deepseek",
    "model": "deepseek-chat",
    "latency_ms": null,
    "test_response": null,
    "error": "API Key 无效或已过期"
  }
}
```

**实现说明:** 调用 `BaseProvider.chat([{"role": "user", "content": "Hi"}], model)` 进行测试，捕获异常返回错误信息。

---

### 4.4 更新提供商配置

#### PUT /providers/{name}

**路径参数:** 同 4.2

**请求体:**

```json
{
  "model": "deepseek-coder",
  "temperature": 0.5,
  "max_tokens": 4000,
  "base_url": "https://api.deepseek.com"
}
```

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `model` | string | 否 | 模型名称 |
| `temperature` | float | 否 | 温度参数，0.0 ~ 2.0 |
| `max_tokens` | string | 否 | 最大 token 数，1 ~ 100000 |
| `base_url` | string | 否 | API 基础 URL（仅 OpenAI/DeepSeek） |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "提供商配置已更新",
  "data": {
    "name": "deepseek",
    "updated_fields": ["model", "temperature"],
    "config": {
      "model": "deepseek-coder",
      "temperature": 0.5,
      "max_tokens": 2000
    }
  }
}
```

**错误响应:**

```json
{
  "code": 40001,
  "message": "参数验证失败: temperature 必须在 0.0 ~ 2.0 之间",
  "data": null
}
```

**持久化:** 同配置管理，写入 `config/config.yaml`。

---

## 五、模板管理 API

对应现有 `ReportGenerator`（`src/generators/report_generator.py`）和 `config/templates/` 目录。

### 5.1 获取模板列表

#### GET /templates

扫描 `config/templates/` 目录下的 `.md.j2` 文件。

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "default_template": "default",
    "templates": [
      {
        "name": "default",
        "file_path": "config/templates/default.md.j2",
        "file_size": 512,
        "modified_at": "2026-06-18T15:30:00+08:00",
        "is_default": true
      }
    ]
  }
}
```

**`name` 提取规则:** 文件名去掉 `.md.j2` 后缀，如 `default.md.j2` -> `default`。

---

### 5.2 获取模板内容

#### GET /templates/{name}

**路径参数:**

| 参数 | 类型 | 说明 |
|------|------|------|
| `name` | string | 模板名称（不含后缀） |

**查询参数:**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `format` | string | 否 | `"json"` | 可选 `json`/`raw` |

**`format=json` 响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "name": "default",
    "file_path": "config/templates/default.md.j2",
    "content": "# 工作日报\n\n**日期：** {{ date }}\n...",
    "variables": ["date", "generated_at", "overview", "details", "plans"],
    "modified_at": "2026-06-18T15:30:00+08:00"
  }
}
```

**`variables` 提取说明:** 通过正则匹配 `{{ variable_name }}` 提取模板中使用的变量名，便于前端知道需要传入哪些数据。

**`format=raw` 响应:** 直接返回模板原始内容，`Content-Type: text/plain; charset=utf-8`。

---

### 5.3 创建/更新模板

#### PUT /templates/{name}

**路径参数:** 同 5.2

**请求体:**

```json
{
  "content": "# 工作日报\n\n**日期：** {{ date }}\n\n{{ overview }}\n"
}
```

**成功响应 -- 创建 (201 Created):**

```json
{
  "code": 0,
  "message": "模板已创建",
  "data": {
    "name": "custom",
    "file_path": "config/templates/custom.md.j2",
    "created": true
  }
}
```

**成功响应 -- 更新 (200 OK):**

```json
{
  "code": 0,
  "message": "模板已更新",
  "data": {
    "name": "default",
    "file_path": "config/templates/default.md.j2",
    "created": false
  }
}
```

**模板校验:** 保存前尝试用 Jinja2 解析模板内容，语法错误则拒绝保存。

**错误响应:**

```json
{
  "code": 40001,
  "message": "模板语法错误: Jinja2 TemplateSyntaxError at line 3",
  "data": null
}
```

---

### 5.4 预览模板渲染效果

#### POST /templates/{name}/preview

用示例数据渲染模板，让前端实时预览效果。

**路径参数:** 同 5.2

**请求体 (可选，提供自定义示例数据):**

```json
{
  "sample_data": {
    "date": "2026-06-19",
    "generated_at": "2026-06-19 10:30:00",
    "overview": "今日完成了用户认证模块开发和单元测试编写。",
    "details": [
      {
        "time": "10:30",
        "content": "实现 JWT 验证逻辑",
        "files": ["src/auth.py"]
      }
    ],
    "plans": ["完成功能测试", "代码审查"]
  }
}
```

**不提供 `sample_data` 时:** 使用内置默认示例数据。

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "name": "default",
    "rendered_content": "# 工作日报\n\n**日期：** 2026-06-19\n..."
  }
}
```

---

### 5.5 删除模板

#### DELETE /templates/{name}

**限制:** 不允许删除当前正在使用的默认模板（`report.template` 配置值）。

**路径参数:** 同 5.2

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "模板已删除",
  "data": {
    "name": "custom"
  }
}
```

**错误响应:**

```json
{
  "code": 40001,
  "message": "不能删除当前默认模板: default",
  "data": null
}
```

---

## 六、系统状态 API

### 6.1 健康检查

#### GET /health

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "healthy",
    "version": "0.1.0",
    "uptime_seconds": 3600,
    "timestamp": "2026-06-19T10:30:00+08:00"
  }
}
```

---

### 6.2 获取系统状态

#### GET /status

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "version": "0.1.0",
    "server": {
      "host": "0.0.0.0",
      "port": 8000,
      "uptime_seconds": 3600
    },
    "config": {
      "config_path": "./config/config.yaml",
      "config_loaded": true,
      "default_provider": "deepseek",
      "providers_configured": ["openai", "claude", "deepseek"],
      "default_template": "default",
      "output_dir": "./reports"
    },
    "tasks": {
      "total": 15,
      "pending": 0,
      "processing": 1,
      "completed": 13,
      "failed": 1
    },
    "reports": {
      "total_count": 45,
      "total_size_bytes": 92160,
      "latest_report_date": "2026-06-19"
    },
    "environment": {
      "python_version": "3.11.5",
      "git_available": true,
      "git_version": "2.42.0"
    }
  }
}
```

**字段说明:**

| 字段 | 说明 |
|------|------|
| `config.providers_configured` | 已配置 API Key 的提供商列表 |
| `tasks.*` | 当前任务队列状态（基于内存或简单持久化） |
| `reports.*` | 扫描 `output_dir` 的统计信息 |
| `environment.git_available` | 系统是否安装了 Git |

---

### 6.3 获取任务队列状态

#### GET /status/tasks

**查询参数:**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| `status` | string | 否 | - | 筛选状态：`pending`/`processing`/`completed`/`failed` |
| `limit` | int | 否 | 10 | 返回最近 N 条任务 |

**成功响应 (200 OK):**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "summary": {
      "total": 15,
      "pending": 0,
      "processing": 1,
      "completed": 13,
      "failed": 1
    },
    "recent_tasks": [
      {
        "task_id": "task_a1b2c3d4",
        "status": "processing",
        "progress": {
          "step": "ai_processing",
          "step_label": "AI 正在分析提交记录...",
          "percent": 60
        },
        "params": {
          "repo_path": "D:/projects/my-repo",
          "from_date": "2026-06-19",
          "to_date": "2026-06-19",
          "provider": "deepseek"
        },
        "created_at": "2026-06-19T10:30:00+08:00"
      }
    ]
  }
}
```

---

## 七、接口总览

| # | HTTP 方法 | URL 路径 | 说明 | 对应现有代码 |
|---|-----------|----------|------|-------------|
| 1 | POST | `/api/v1/reports/generate` | 异步生成日报 | `Engine.generate_report()` |
| 2 | GET | `/api/v1/reports/tasks/{task_id}` | 查询任务状态 | 新增任务管理 |
| 3 | POST | `/api/v1/reports/generate/sync` | 同步生成日报 | `Engine.generate_report()` |
| 4 | POST | `/api/v1/reports/preview-commits` | 预览 Git 提交 | `GitExtractor.extract_commits()` |
| 5 | GET | `/api/v1/reports` | 报告列表 | 扫描输出目录 |
| 6 | GET | `/api/v1/reports/{report_id}` | 报告详情 | 文件读取 |
| 7 | GET | `/api/v1/reports/{report_id}/download` | 下载报告 | 文件读取 |
| 8 | DELETE | `/api/v1/reports/{report_id}` | 删除报告 | 文件删除 |
| 9 | GET | `/api/v1/config` | 获取全部配置 | `ConfigManager.config` |
| 10 | GET | `/api/v1/config/{key}` | 获取指定配置 | `ConfigManager.get()` |
| 11 | PUT | `/api/v1/config/{key}` | 更新配置 | 新增 `ConfigManager.set()` |
| 12 | PATCH | `/api/v1/config` | 批量更新配置 | 新增 `ConfigManager.set()` |
| 13 | GET | `/api/v1/providers` | 提供商列表 | `AIProcessor._create_provider()` |
| 14 | GET | `/api/v1/providers/{name}` | 提供商详情 | `AIProcessor._create_provider()` |
| 15 | POST | `/api/v1/providers/{name}/test` | 测试连接 | `BaseProvider.chat()` |
| 16 | PUT | `/api/v1/providers/{name}` | 更新提供商配置 | 新增 `ConfigManager.set()` |
| 17 | GET | `/api/v1/templates` | 模板列表 | 扫描 `config/templates/` |
| 18 | GET | `/api/v1/templates/{name}` | 模板内容 | 文件读取 |
| 19 | PUT | `/api/v1/templates/{name}` | 创建/更新模板 | 文件写入 |
| 20 | POST | `/api/v1/templates/{name}/preview` | 预览模板渲染 | `ReportGenerator` Jinja2 |
| 21 | DELETE | `/api/v1/templates/{name}` | 删除模板 | 文件删除 |
| 22 | GET | `/api/v1/health` | 健康检查 | 新增 |
| 23 | GET | `/api/v1/status` | 系统状态 | 新增 |
| 24 | GET | `/api/v1/status/tasks` | 任务队列状态 | 新增任务管理 |

---

## 八、需要新增/重构的后端模块

基于以上 API 设计，现有代码需要以下改动：

### 8.1 新增模块

| 模块 | 说明 |
|------|------|
| `src/api/` | API 路由层，使用 FastAPI |
| `src/api/routes/reports.py` | 报告相关路由 |
| `src/api/routes/config.py` | 配置管理路由 |
| `src/api/routes/providers.py` | 提供商管理路由 |
| `src/api/routes/templates.py` | 模板管理路由 |
| `src/api/routes/status.py` | 系统状态路由 |
| `src/api/schemas/` | 请求/响应 Pydantic 模型 |
| `src/api/task_manager.py` | 异步任务队列管理 |

### 8.2 需要重构的现有模块

| 模块 | 改动 | 原因 |
|------|------|------|
| `src/utils/config_manager.py` | 新增 `set()` 和 `_save_config()` 方法 | 支持配置写入 |
| `src/engine.py` | 组件创建解耦，支持依赖注入 | API 层复用 |
| `src/processors/ai_processor.py` | 进度回调机制 | 前端进度展示 |
| `src/generators/report_generator.py` | 支持内存输出（不写文件） | API 直接返回内容 |
| `src/extractors/git_extractor.py` | `CommitInfo` 添加 `to_dict()` 方法 | JSON 序列化 |

### 8.3 新增依赖

```
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.5.0
aiofiles>=23.2.0
```
