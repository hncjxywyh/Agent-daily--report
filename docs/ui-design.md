# Daily Report Agent - Web UI 设计文档

## 技术选型

**前端框架**: Streamlit (快速原型) / React + Ant Design (长期版本)

**设计原则**:
- 左右分栏布局：左侧控制面板，右侧内容区
- 一键生成为核心交互
- 实时预览与编辑
- 响应式设计，支持多端访问

---

## 1. 主页/仪表盘

### 页面布局

```
+------------------------------------------------------------------+
|  顶部导航栏 (Logo + 页面切换 + 用户信息)                           |
+------------------+-----------------------------------------------+
|                  |                                               |
|  快速操作区       |  最近日报列表                                  |
|  (左侧边栏)      |  (右侧主内容区)                                |
|                  |                                               |
|  - 今日日报按钮   |  +------------------------------------------+|
|  - 选择仓库      |  | 日报卡片 1 (2026-06-18)                   ||
|  - 时间范围      |  | 摘要: 完成了用户认证模块开发...              ||
|  - 生成按钮      |  | 提交数: 15 | 代码变更: +320/-45           ||
|                  |  +------------------------------------------+|
|  统计卡片        |  | 日报卡片 2 (2026-06-17)                   ||
|  - 本周日报数    |  | 摘要: 修复了登录页面的样式问题...            ||
|  - 本周提交数    |  | 提交数: 8 | 代码变更: +150/-30            ||
|  - 连续天数      |  +------------------------------------------+|
|                  |  | ...                                      ||
|                  |  +------------------------------------------+|
+------------------+-----------------------------------------------+
```

### 核心组件

#### 1.1 顶部导航栏 (TopNavBar)
```
组件结构:
├── Logo + 标题 "Daily Report Agent"
├── 页面导航菜单
│   ├── 仪表盘 (当前页)
│   ├── 生成报告
│   ├── 历史报告
│   └── 设置
└── 用户信息区 (可选)
```

**交互**:
- 点击 Logo 返回首页
- 当前页面高亮显示
- 响应式：移动端折叠为汉堡菜单

#### 1.2 快速操作面板 (QuickActionPanel)
```
组件结构:
├── 仓库选择器 (RepoSelector)
│   ├── 下拉选择已保存的仓库
│   ├── "添加新仓库" 按钮
│   └── 最近使用仓库快捷列表
├── 时间范围选择器 (DateRangePicker)
│   ├── 快捷按钮组: [今天] [昨天] [本周] [上周]
│   └── 自定义日期范围选择器
├── AI 提供商选择 (ProviderSelector)
│   ├── 下拉选择: DeepSeek / OpenAI / Claude
│   └── API 状态指示灯 (绿色/红色/灰色)
└── 生成按钮 (GenerateButton)
    └── 大按钮 "生成今日日报"
```

**数据展示**:
- 仓库列表从 `config.yaml` 的 `git.repos` 读取
- API 状态通过调用 `/api/health` 检测
- 时间范围默认选中"今天"

**交互流程**:
```
用户选择仓库 → 选择时间范围 → 选择 AI 提供商 → 点击生成
                ↓
        跳转到报告生成页，显示进度
```

#### 1.3 统计卡片区 (StatsCards)
```
组件结构:
├── 本周日报数 (WeeklyReportCount)
│   ├── 数字: 5
│   └── 标签: "本周已生成"
├── 本周提交数 (WeeklyCommitCount)
│   ├── 数字: 47
│   └── 标签: "本周总提交"
└── 连续天数 (StreakDays)
    ├── 数字: 12
    └── 标签: "连续生成天数"
```

**数据来源**:
- 扫描 `reports/` 目录统计日报数量
- 调用 Git API 统计提交数
- 计算连续生成日报的天数

#### 1.4 最近日报列表 (RecentReportsList)
```
组件结构:
├── 日报卡片 (ReportCard) × N
│   ├── 日期标签: "2026-06-18 周三"
│   ├── 摘要文本: "完成了用户认证模块开发..."
│   ├── 统计信息:
│   │   ├── 提交数: 15
│   │   ├── 代码变更: +320/-45
│   │   └── 生成时间: "17:33"
│   └── 操作按钮:
│       ├── [预览] → 跳转预览页
│       ├── [编辑] → 跳转编辑页
│       └── [导出] → 下拉菜单 (复制/下载PDF)
└── "查看更多" 链接 → 跳转历史报告页
```

**交互**:
- 点击卡片标题/摘要 → 预览日报
- 点击 [编辑] → 进入编辑模式
- 点击 [导出] → 显示导出选项
- 鼠标悬停 → 显示阴影效果

---

## 2. 报告生成页

### 页面布局

```
+------------------------------------------------------------------+
|  顶部导航栏                                                       |
+------------------+-----------------------------------------------+
|                  |                                               |
|  生成配置面板     |  生成进度区                                    |
|  (左侧)         |  (右侧)                                       |
|                  |                                               |
|  仓库选择        |  +------------------------------------------+|
|  ┌────────────┐  |  | 步骤 1: 提取提交记录 ✓                    ||
|  │ /path/to/  │  |  ████████████████████ 100%                 ||
|  │ repo       │  |  找到 15 条提交记录                         ||
|  └────────────┘  |  +------------------------------------------+|
|                  |  | 步骤 2: AI 分析中...                      ||
|  时间范围        |  | ████████░░░░░░░░░░░░ 40%                  ||
|  [今天][昨天]    |  | 正在调用 DeepSeek API...                  ||
|  [本周][上周]    |  +------------------------------------------+|
|  ┌────────────┐  |  | 步骤 3: 生成报告                          ||
|  │ 2026-06-18 │  |  ░░░░░░░░░░░░░░░░░░░░ 0%                   ||
|  │ 至         │  |  等待中...                                  ||
|  │ 2026-06-18 │  +------------------------------------------+|
|  └────────────┘  |                                               |
|                  |  [生成完成后的预览区]                           |
|  AI 提供商       |  +------------------------------------------+|
|  [DeepSeek ▼]   |  | # 工作日报 2026-06-18                     ||
|                  |  | ## 工作概述                               ||
|  高级选项 (折叠)  |  | 今日完成了用户认证模块的开发...              ||
|  ├── 模板选择    |  |                                          ||
|  ├── 排除规则    |  | ## 详细工作内容                           ||
|  └── 自定义提示  |  | ...                                      ||
|                  |  +------------------------------------------+|
|                  |                                               |
|  [开始生成]      |  [保存] [复制] [导出] [重新生成]               |
+------------------+-----------------------------------------------+
```

### 核心组件

#### 2.1 生成配置面板 (GenerateConfigPanel)
```
组件结构:
├── 仓库选择器 (RepoSelector)
│   ├── 已保存仓库下拉列表
│   ├── 手动输入路径
│   └── 浏览文件夹按钮
├── 时间范围选择器 (DateRangeSelector)
│   ├── 快捷按钮组
│   │   ├── [今天] → from=today, to=now
│   │   ├── [昨天] → from=yesterday, to=yesterday
│   │   ├── [本周] → from=monday, to=now
│   │   └── [上周] → from=last_monday, to=last_sunday
│   └── 自定义日期选择器
│       ├── 开始日期 DateInput
│       └── 结束日期 DateInput
├── AI 提供商选择 (ProviderSelector)
│   ├── 下拉选择框
│   └── 状态指示灯 + "测试连接" 按钮
├── 高级选项 (AdvancedOptions) - 可折叠
│   ├── 模板选择 (TemplateSelector)
│   │   └── 下拉选择: default / detailed / concise
│   ├── 排除规则 (ExcludeRules)
│   │   ├── 排除 merge commits 复选框
│   │   └── 自定义排除模式输入框
│   └── 自定义提示 (CustomPrompt)
│       └── 文本框: "可添加额外指令给 AI..."
└── 生成按钮 (GenerateButton)
    └── 主按钮 "开始生成日报"
```

**状态管理**:
```python
# Streamlit session_state
st.session_state.repo_path = ""
st.session_state.from_date = datetime.now()
st.session_state.to_date = datetime.now()
st.session_state.provider = "deepseek"
st.session_state.generation_status = "idle"  # idle/generating/completed/error
st.session_state.report_data = None
```

#### 2.2 生成进度区 (GenerationProgress)
```
组件结构:
├── 步骤指示器 (StepIndicator)
│   ├── 步骤 1: 提取提交记录
│   │   ├── 状态图标 (✓/●/○)
│   │   ├── 进度条
│   │   └── 状态文本
│   ├── 步骤 2: AI 分析
│   │   ├── 状态图标
│   │   ├── 进度条 (带动画)
│   │   └── 状态文本 "正在调用 {provider} API..."
│   └── 步骤 3: 生成报告
│       ├── 状态图标
│       ├── 进度条
│       └── 状态文本
├── 实时日志 (RealtimeLog)
│   └── 滚动文本框显示详细日志
└── 统计信息 (GenerationStats)
    ├── 提交数量: 15
    ├── 文件变更: 23
    ├── 代码行数: +320/-45
    └── 耗时: 3.2s
```

**交互流程**:
```
点击 "开始生成" →
  1. 验证输入 (仓库路径存在? 日期有效?)
  2. 调用 /api/generate (SSE 长连接)
  3. 实时更新进度条和日志
  4. 完成后显示预览区
```

#### 2.3 报告预览区 (ReportPreview) - 生成完成后显示
```
组件结构:
├── 预览工具栏 (PreviewToolbar)
│   ├── [保存] → 保存到文件
│   ├── [复制] → 复制到剪贴板
│   ├── [导出] → 下拉: PDF / Word / Markdown
│   ├── [编辑] → 切换到编辑模式
│   └── [重新生成] → 重新调用 AI
├── Markdown 渲染区 (MarkdownRenderer)
│   └── 使用 st.markdown() 渲染
└── 编辑模式 (EditMode) - 点击 [编辑] 后
    ├── 富文本编辑器 或
    └── Markdown 源码编辑器
```

---

## 3. 历史报告页

### 页面布局

```
+------------------------------------------------------------------+
|  顶部导航栏                                                       |
+------------------+-----------------------------------------------+
|                  |                                               |
|  筛选面板        |  报告列表                                      |
|  (左侧)         |  (右侧)                                       |
|                  |                                               |
|  搜索框          |  视图切换: [列表] [日历] [网格]                 |
|  ┌────────────┐  |                                               |
|  │ 🔍 搜索... │  |  列表视图:                                    |
|  └────────────┘  |  +------------------------------------------+|
|                  |  | 日期      | 摘要           | 操作         ||
|  日期范围        |  |-----------|----------------|--------------||
|  [开始] ~ [结束] |  | 06-18     | 完成了用户认证  | [查看][编辑] ||
|                  |  | 06-17     | 修复登录样式    | [查看][编辑] ||
|  仓库筛选        |  | 06-16     | 数据库优化      | [查看][编辑] ||
|  [全部仓库 ▼]   |  | ...       | ...            | ...          ||
|                  |  +------------------------------------------+|
|  排序方式        |                                               |
|  [日期降序 ▼]   |  日历视图:                                    |
|                  |  +------------------------------------------+|
|  统计信息        |  | < 2026年6月 >                             ||
|  总日报数: 45    |  | 日 一 二 三 四 五 六                      ||
|  本月: 12       |  |     1  2  3  4  5  6                      ||
|  本周: 5        |  |  7  8  9  10 11 12 13                     ||
|                  |  |  14 15 16 17 [18] 19 20                  ||
|  批量操作        |  |  21 22 23 24 25 26 27                     ||
|  [全选] [导出]   |  |  28 29 30                                ||
|  [删除]          |  +------------------------------------------+|
+------------------+-----------------------------------------------+
```

### 核心组件

#### 3.1 筛选面板 (FilterPanel)
```
组件结构:
├── 搜索框 (SearchBox)
│   ├── 输入框: "搜索日报内容..."
│   └── 搜索按钮
├── 日期范围筛选 (DateFilter)
│   ├── 快捷选项: [本月] [上月] [全部]
│   └── 自定义日期范围
├── 仓库筛选 (RepoFilter)
│   └── 多选下拉框
├── 排序选择 (SortSelector)
│   └── 下拉: 日期降序 / 日期升序 / 提交数
└── 批量操作 (BatchActions)
    ├── 全选复选框
    ├── [导出选中] 按钮
    └── [删除选中] 按钮
```

#### 3.2 报告列表 (ReportList) - 列表视图
```
组件结构:
├── 表头 (TableHeader)
│   ├── 日期
│   ├── 摘要
│   ├── 提交数
│   ├── 代码变更
│   └── 操作
└── 报告行 (ReportRow) × N
    ├── 复选框
    ├── 日期: "2026-06-18"
    ├── 摘要: "完成了用户认证模块开发..."
    ├── 提交数: 15
    ├── 代码变更: +320/-45
    └── 操作按钮:
        ├── [查看] → 预览页
        ├── [编辑] → 编辑模式
        ├── [下载] → 下载 Markdown
        └── [删除] → 确认后删除
```

**交互**:
- 点击行 → 展开预览摘要
- 双击行 → 跳转完整预览
- 勾选复选框 → 选中用于批量操作
- 拖拽列头 → 调整列宽

#### 3.3 日历视图 (CalendarView)
```
组件结构:
├── 月份导航 (MonthNavigator)
│   ├── [< 上月] 按钮
│   ├── "2026年6月" 标题
│   └── [下月 >] 按钮
├── 星期表头 (WeekdayHeader)
│   └── 日 一 二 三 四 五 六
└── 日期格子 (DateCell) × 35/42
    ├── 日期数字
    ├── 日报指示点 (有日报时显示绿点)
    └── 点击事件 → 显示该日日报摘要弹窗
```

**交互**:
- 点击有日报的日期 → 弹出日报摘要
- 点击无日报的日期 → 跳转生成页，预填日期
- 拖拽选择日期范围 → 批量导出

#### 3.4 批量操作确认弹窗 (BatchActionModal)
```
组件结构:
├── 标题: "确认删除"
├── 内容: "确定要删除选中的 3 份日报吗？"
├── 警告: "此操作不可撤销"
└── 按钮: [取消] [确认删除]
```

---

## 4. 设置页

### 页面布局

```
+------------------------------------------------------------------+
|  顶部导航栏                                                       |
+------------------------------------------------------------------+
|                                                                   |
|  设置页面                                                          |
|  ┌─────────────────────────────────────────────────────────────┐ |
|  │ [AI 配置] [Git 配置] [报告配置] [存储配置] [关于]           │ |
|  └─────────────────────────────────────────────────────────────┘ |
|                                                                   |
|  AI 配置选项卡                                                    |
|  +-------------------------------------------------------------+|
|  | 默认 AI 提供商                                               ||
|  | [DeepSeek ▼]                                                 ||
|  |                                                              ||
|  | DeepSeek 配置                                                ||
|  | ┌─────────────────────────────────────────────────────────┐ ||
|  | │ API Key: [••••••••••••••••] [测试连接]                  │ ||
|  | │ 模型: [deepseek-chat ▼]                                 │ ||
|  | │ 温度: [0.7] ─────────●──────────                       │ ||
|  | │ 最大 Tokens: [2000]                                     │ ||
|  | └─────────────────────────────────────────────────────────┘ ||
|  |                                                              ||
|  | OpenAI 配置                                                  ||
|  | ┌─────────────────────────────────────────────────────────┐ ||
|  | │ API Key: [未配置] [配置]                                │ ||
|  | │ 模型: [gpt-3.5-turbo ▼]                                │ ||
|  | │ 温度: [0.7] ─────────●──────────                       │ ||
|  | │ 最大 Tokens: [2000]                                     │ ||
|  | └─────────────────────────────────────────────────────────┘ ||
|  |                                                              ||
|  | Claude 配置                                                  ||
|  | ┌─────────────────────────────────────────────────────────┐ ||
|  | │ API Key: [未配置] [配置]                                │ ||
|  | │ 模型: [claude-3-sonnet ▼]                              │ ||
|  | │ 温度: [0.7] ─────────●──────────                       │ ||
|  | │ 最大 Tokens: [2000]                                     │ ||
|  | └─────────────────────────────────────────────────────────┘ ||
|  +-------------------------------------------------------------+|
|                                                                   |
|  [保存设置]  [重置为默认]                                          |
+------------------------------------------------------------------+
```

### 核心组件

#### 4.1 设置选项卡 (SettingsTabs)
```
组件结构:
├── AI 配置选项卡 (AIConfigTab)
├── Git 配置选项卡 (GitConfigTab)
├── 报告配置选项卡 (ReportConfigTab)
├── 存储配置选项卡 (StorageConfigTab)
└── 关于选项卡 (AboutTab)
```

#### 4.2 AI 配置表单 (AIConfigForm)
```
组件结构:
├── 默认提供商选择 (DefaultProvider)
│   └── 单选按钮组: DeepSeek / OpenAI / Claude
├── 提供商配置卡片 (ProviderCard) × 3
│   ├── 提供商名称 + Logo
│   ├── API Key 输入框
│   │   ├── 密码输入框 (显示/隐藏切换)
│   │   └── [测试连接] 按钮
│   ├── 模型选择下拉框
│   ├── 温度滑块 (0.0 ~ 1.0)
│   ├── 最大 Tokens 输入框
│   └── 状态指示器 (已配置/未配置/连接失败)
└── 高级设置 (AdvancedAI)
    ├── 超时时间 (秒)
    └── 重试次数
```

**交互流程**:
```
输入 API Key → 点击 [测试连接] →
  成功: 显示绿色勾号，保存配置
  失败: 显示红色错误信息，不保存
```

**验证规则**:
- API Key: 非空，格式验证
- 模型: 必须选择
- 温度: 0.0 ~ 1.0
- Tokens: 正整数

#### 4.3 Git 配置表单 (GitConfigForm)
```
组件结构:
├── 仓库管理 (RepoManager)
│   ├── 已保存仓库列表
│   │   ├── 仓库路径
│   │   ├── 别名
│   │   └── [删除] 按钮
│   └── [添加仓库] 按钮
│       ├── 路径输入框
│       ├── 别名输入框
│       └── [浏览] 按钮
├── 默认分支 (DefaultBranch)
│   └── 输入框: "main"
├── 提交过滤 (CommitFilter)
│   ├── 包含 Merge Commits 复选框
│   └── 最大提交数 输入框: 100
└── 排除规则 (ExcludeRules)
    ├── 排除模式列表
    │   ├── "chore: *" (自动生成)
    │   ├── "Merge branch *" (合并提交)
    │   └── [删除] [编辑]
    └── [添加规则] 按钮
```

#### 4.4 报告配置表单 (ReportConfigForm)
```
组件结构:
├── 模板选择 (TemplateSelector)
│   ├── 模板列表
│   │   ├── default.md.j2 (默认模板)
│   │   ├── detailed.md.j2 (详细模板)
│   │   └── concise.md.j2 (简洁模板)
│   ├── 模板预览区
│   └── [上传自定义模板] 按钮
├── 输出设置 (OutputSettings)
│   ├── 输出目录: [./reports]
│   ├── 文件名模式: [daily-report-{date}.md]
│   └── 日期格式: [%Y-%m-%d]
├── 内容设置 (ContentSettings)
│   ├── 包含文件列表 复选框
│   ├── 包含代码统计 复选框
│   └── 包含明日计划 复选框
└── 自定义提示词 (CustomPrompt)
    └── 文本框: "可添加额外指令给 AI，如：重点关注性能优化..."
```

#### 4.5 操作按钮区 (ActionButtons)
```
组件结构:
├── [保存设置] → 保存到 config.yaml
├── [重置为默认] → 恢复默认值
└── [导出配置] → 下载 config.yaml
```

---

## 5. 报告预览页

### 页面布局

```
+------------------------------------------------------------------+
|  顶部导航栏                                                       |
+------------------+-----------------------------------------------+
|                  |                                               |
|  侧边信息栏      |  报告内容区                                    |
|  (左侧)         |  (右侧)                                       |
|                  |                                               |
|  报告信息        |  工具栏                                        |
|  ┌────────────┐  |  [编辑] [复制] [导出 ▼] [打印] [分享]          |
|  │ 日期:      │  |                                               |
|  │ 2026-06-18 │  |  +------------------------------------------+|
|  │            │  |  |                                          ||
|  │ 生成时间:  │  |  |  # 工作日报                               ||
|  │ 17:33:02   │  |  |  日期: 2026-06-18                        ||
|  │            │  |  |                                          ||
|  │ AI 提供商: |  |  |  ## 工作概述                              ||
|  │ DeepSeek   │  |  |  今日主要完成了用户认证模块的开发工作，    ||
|  │            │  |  |  包括登录、注册、JWT Token 等功能。        ||
|  │ 统计:      │  |  |                                          ||
|  │ 提交: 15   │  |  |  ## 详细工作内容                          ||
|  │ 文件: 23   │  |  |                                          ||
|  │ +320/-45   │  |  |  ### 09:30 - 用户登录功能                 ||
|  │            │  |  |  - 实现了用户名密码登录                    ||
|  └────────────┘  |  |  - 添加了 JWT Token 生成                  ||
|                  |  |  - 修改文件:                              ||
|  原始提交记录    |  |    - src/auth/login.py                    ||
|  ┌────────────┐  |  |    - src/auth/token.py                   ||
|  │ 09:30      │  |  |                                          ||
│  │ feat: add  │  |  |  ### 10:15 - 用户注册功能                 ||
│  │ login      │  |  |  - 实现了用户注册接口                     ||
│  │            │  |  |  - 添加了邮箱验证                         ||
│  │ 10:15      │  |  |  - 修改文件:                              ||
│  │ feat: add  │  |  |    - src/auth/register.py                ||
│  │ register   │  |  |    - src/utils/email.py                  ||
│  │            │  |  |                                          ||
│  │ ...        │  |  |  ## 明日计划                              ||
│  │            │  |  |  - 完善用户权限管理                       ||
│  │            │  |  |  - 编写单元测试                           ||
│  │            │  |  |  - 代码审查和优化                         ||
│  └────────────┘  |  +------------------------------------------+|
|                  |                                               |
+------------------+-----------------------------------------------+
```

### 核心组件

#### 5.1 侧边信息栏 (SidebarInfo)
```
组件结构:
├── 报告元数据 (ReportMetadata)
│   ├── 日期: "2026-06-18"
│   ├── 生成时间: "17:33:02"
│   ├── AI 提供商: "DeepSeek"
│   └── 模板: "default"
├── 统计卡片 (StatsCard)
│   ├── 提交数量: 15
│   ├── 变更文件: 23
│   ├── 代码增加: +320
│   └── 代码删除: -45
├── 原始提交记录 (RawCommits)
│   ├── 提交列表 (可折叠)
│   │   ├── 时间: 09:30
│   │   ├── 消息: "feat: add user login"
│   │   └── 文件数: 3
│   └── "展开全部" 链接
└── 操作历史 (ActionHistory)
    ├── 17:33 - 生成报告
    ├── 17:35 - 用户编辑
    └── 17:40 - 导出 PDF
```

#### 5.2 工具栏 (PreviewToolbar)
```
组件结构:
├── [编辑] 按钮
│   └── 切换到编辑模式
├── [复制] 按钮
│   └── 复制 Markdown 到剪贴板
├── [导出] 下拉菜单
│   ├── 导出为 Markdown
│   ├── 导出为 PDF
│   ├── 导出为 Word
│   └── 导出为 HTML
├── [打印] 按钮
│   └── 打开打印预览
└── [分享] 按钮
    ├── 复制分享链接
    └── 发送到邮件
```

#### 5.3 报告渲染区 (ReportRenderer)
```
组件结构:
├── 渲染模式 (ViewMode)
│   ├── 预览模式 (Preview) - 默认
│   │   └── 使用 Markdown 渲染器
│   └── 编辑模式 (Edit)
│       ├── 富文本编辑器 (WYSIWYG)
│       └── 源码编辑器 (Markdown)
├── Markdown 内容 (MarkdownContent)
│   └── 使用 st.markdown() 或 streamlit-markdown 渲染
└── 编辑工具栏 (EditToolbar) - 编辑模式下显示
    ├── 加粗 / 斜体 / 标题
    ├── 列表 / 引用 / 代码
    └── [保存] [取消]
```

**编辑模式交互**:
```
点击 [编辑] →
  切换到编辑模式
  显示编辑工具栏
  内容变为可编辑
  ↓
编辑完成 →
  点击 [保存] → 保存修改
  点击 [取消] → 放弃修改，恢复原内容
```

#### 5.4 导出对话框 (ExportModal)
```
组件结构:
├── 标题: "导出报告"
├── 格式选择
│   ├── Markdown (.md) - 默认
│   ├── PDF (.pdf)
│   ├── Word (.docx)
│   └── HTML (.html)
├── 选项
│   ├── 包含样式 复选框
│   ├── 包含统计信息 复选框
│   └── 自定义文件名 输入框
├── 预览区
│   └── 显示导出效果预览
└── 按钮: [取消] [导出]
```

---

## 数据流设计

### 页面间数据传递

```mermaid
graph LR
    A[主页] -->|选择仓库/日期| B[报告生成页]
    A -->|点击日报| E[报告预览页]
    B -->|生成完成| E
    C[历史报告页] -->|点击日报| E
    E -->|编辑保存| C
    D[设置页] -->|配置更新| B
```

### API 接口设计

```python
# 1. 生成日报
POST /api/generate
Request:
{
    "repo_path": "/path/to/repo",
    "from_date": "2026-06-18",
    "to_date": "2026-06-18",
    "provider": "deepseek",
    "template": "default"
}
Response (SSE):
event: progress
data: {"step": 1, "status": "running", "message": "正在提取提交记录..."}

event: complete
data: {"report_path": "./reports/2026-06-18.md", "stats": {...}}

# 2. 获取日报列表
GET /api/reports?month=2026-06&repo=all&sort=date_desc
Response:
{
    "reports": [
        {
            "date": "2026-06-18",
            "summary": "完成了用户认证模块开发...",
            "stats": {"commits": 15, "files": 23, "additions": 320, "deletions": 45}
        }
    ],
    "total": 45
}

# 3. 获取单个日报
GET /api/reports/2026-06-18
Response:
{
    "date": "2026-06-18",
    "content": "# 工作日报\n...",
    "metadata": {...}
}

# 4. 更新日报
PUT /api/reports/2026-06-18
Request:
{
    "content": "# 工作日报\n... (编辑后的内容)"
}

# 5. 删除日报
DELETE /api/reports/2026-06-18

# 6. 批量导出
POST /api/reports/export
Request:
{
    "dates": ["2026-06-18", "2026-06-17"],
    "format": "pdf"
}

# 7. 测试 AI 连接
POST /api/test-connection
Request:
{
    "provider": "deepseek",
    "api_key": "sk-xxx"
}

# 8. 保存设置
POST /api/settings
Request:
{
    "ai": {...},
    "git": {...},
    "report": {...}
}
```

---

## Streamlit 实现示例

### 主页实现

```python
# pages/1_主页.py
import streamlit as st
from datetime import datetime, timedelta
from src.engine import Engine
from src.utils.config_manager import ConfigManager

def main():
    st.set_page_config(page_title="Daily Report Agent", layout="wide")

    # 顶部导航
    st.title("📊 Daily Report Agent")

    # 左右分栏
    col1, col2 = st.columns([1, 3])

    with col1:
        st.subheader("快速操作")

        # 仓库选择
        config = ConfigManager()
        repos = config.get('git.repos', [])
        repo = st.selectbox("选择仓库", repos)

        # 时间范围
        date_range = st.radio("时间范围", ["今天", "昨天", "本周", "上周"])
        from_date, to_date = calculate_date_range(date_range)

        # AI 提供商
        provider = st.selectbox("AI 提供商", ["deepseek", "openai", "claude"])

        # 生成按钮
        if st.button("🚀 生成今日日报", use_container_width=True):
            st.session_state.generate = True
            st.session_state.repo = repo
            st.session_state.from_date = from_date
            st.session_state.to_date = to_date
            st.session_state.provider = provider
            st.experimental_rerun()

        # 统计卡片
        st.divider()
        col_a, col_b, col_c = st.columns(3)
        col_a.metric("本周日报", "5")
        col_b.metric("本周提交", "47")
        col_c.metric("连续天数", "12")

    with col2:
        st.subheader("最近日报")
        reports = load_recent_reports(5)
        for report in reports:
            with st.expander(f"📅 {report['date']} - {report['summary'][:30]}..."):
                st.write(f"**提交数:** {report['commits']}")
                st.write(f"**代码变更:** +{report['additions']}/-{report['deletions']}")
                col1, col2, col3 = st.columns(3)
                col1.button("查看", key=f"view_{report['date']}")
                col2.button("编辑", key=f"edit_{report['date']}")
                col3.button("导出", key=f"export_{report['date']}")

def calculate_date_range(date_range):
    today = datetime.now()
    if date_range == "今天":
        return today.replace(hour=0, minute=0, second=0), today
    elif date_range == "昨天":
        yesterday = today - timedelta(days=1)
        return yesterday.replace(hour=0, minute=0, second=0), yesterday.replace(hour=23, minute=59, second=59)
    elif date_range == "本周":
        monday = today - timedelta(days=today.weekday())
        return monday.replace(hour=0, minute=0, second=0), today
    elif date_range == "上周":
        last_monday = today - timedelta(days=today.weekday() + 7)
        last_sunday = last_monday + timedelta(days=6)
        return last_monday.replace(hour=0, minute=0, second=0), last_sunday.replace(hour=23, minute=59, second=59)

def load_recent_reports(count):
    # 从 reports/ 目录加载最近的日报
    pass

if __name__ == "__main__":
    main()
```

### 报告生成页实现

```python
# pages/2_生成报告.py
import streamlit as st
from src.engine import Engine
import time

def main():
    st.title("📝 生成报告")

    # 检查是否从主页跳转
    if st.session_state.get('generate'):
        generate_report()
    else:
        show_config_form()

def show_config_form():
    col1, col2 = st.columns([1, 2])

    with col1:
        st.subheader("配置")

        # 仓库选择
        repo = st.text_input("仓库路径", value=st.session_state.get('repo', ''))

        # 时间范围
        col_from, col_to = st.columns(2)
        with col_from:
            from_date = st.date_input("开始日期")
        with col_to:
            to_date = st.date_input("结束日期")

        # AI 提供商
        provider = st.selectbox("AI 提供商", ["deepseek", "openai", "claude"])

        # 高级选项
        with st.expander("高级选项"):
            template = st.selectbox("模板", ["default", "detailed", "concise"])
            custom_prompt = st.text_area("自定义提示词", height=100)

        # 生成按钮
        if st.button("🚀 开始生成", use_container_width=True):
            st.session_state.generate = True
            st.session_state.repo = repo
            st.session_state.from_date = from_date
            st.session_state.to_date = to_date
            st.session_state.provider = provider
            st.experimental_rerun()

    with col2:
        st.subheader("预览")
        st.info("配置参数后点击生成按钮")

def generate_report():
    # 显示进度
    progress_bar = st.progress(0)
    status_text = st.empty()

    # 步骤 1: 提取提交记录
    status_text.text("步骤 1/3: 提取提交记录...")
    progress_bar.progress(10)
    time.sleep(0.5)  # 模拟

    # 步骤 2: AI 分析
    status_text.text("步骤 2/3: AI 分析中...")
    progress_bar.progress(30)

    engine = Engine()
    report_path = engine.generate_report(
        repo_path=st.session_state.repo,
        from_date=st.session_state.from_date,
        to_date=st.session_state.to_date,
        provider=st.session_state.provider
    )
    progress_bar.progress(80)

    # 步骤 3: 生成报告
    status_text.text("步骤 3/3: 生成报告...")
    progress_bar.progress(100)
    status_text.text("✅ 生成完成!")

    # 显示预览
    with open(report_path, 'r', encoding='utf-8') as f:
        content = f.read()

    st.divider()
    st.subheader("报告预览")
    st.markdown(content)

    # 操作按钮
    col1, col2, col3 = st.columns(3)
    col1.download_button("📥 下载 Markdown", content, file_name="report.md")
    col2.button("📋 复制到剪贴板")
    col3.button("🔄 重新生成")

if __name__ == "__main__":
    main()
```

---

## 文件结构

```
Agent-daily-report/
├── app.py                    # Streamlit 主入口
├── pages/
│   ├── 1_主页.py             # 仪表盘
│   ├── 2_生成报告.py         # 报告生成页
│   ├── 3_历史报告.py         # 历史报告页
│   ├── 4_设置.py             # 设置页
│   └── 5_报告预览.py         # 报告预览页
├── components/
│   ├── __init__.py
│   ├── sidebar.py            # 侧边栏组件
│   ├── report_card.py        # 日报卡片组件
│   ├── date_picker.py        # 日期选择器组件
│   ├── stats_card.py         # 统计卡片组件
│   └── export_modal.py       # 导出弹窗组件
├── utils/
│   ├── __init__.py
│   ├── report_manager.py     # 日报管理工具
│   ├── export_utils.py       # 导出工具
│   └── stats_utils.py        # 统计工具
├── src/                      # 原有核心代码
│   ├── engine.py
│   ├── cli.py
│   └── ...
└── config/
    └── config.yaml
```
