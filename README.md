# Daily Report Agent

一个用于从 Git 历史自动生成工作日报的命令行工具。

## 功能特点

- ✅ 自动提取 Git 提交记录
- ✅ AI 智能分析和总结工作内容
- ✅ 支持多个 AI 提供商（OpenAI、Claude）
- ✅ 生成专业的 Markdown 格式日报
- ✅ 支持自定义时间范围
- ✅ 可配置的模板系统

## 安装

### 从源码安装

```bash
# 克隆项目
git clone <repository-url>
cd daily-report-agent

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 安装项目
pip install -e .
```

## 配置

### 1. 设置 AI API Key

```bash
# DeepSeek (默认)
export DEEPSEEK_API_KEY="your-deepseek-api-key"

# OpenAI
export OPENAI_API_KEY="your-openai-api-key"

# 或 Claude
export ANTHROPIC_API_KEY="your-anthropic-api-key"
```

### 2. 配置文件

编辑 `config/config.yaml` 来自定义配置：

```yaml
ai:
  default_provider: deepseek  # 或 openai, claude
  providers:
    deepseek:
      model: deepseek-chat
      temperature: 0.7
    openai:
      model: gpt-3.5-turbo
      temperature: 0.7
    claude:
      model: claude-3-sonnet-20240229
      temperature: 0.7

report:
  output_dir: ./reports
  template: default
```

## 使用方法

### 基本使用

```bash
# 生成今天的日报（使用默认 DeepSeek）
python -m src.cli --repo /path/to/your/project

# 生成指定日期的日报
python -m src.cli --repo /path/to/your/project --from 2024-01-15 --to 2024-01-16

# 使用 OpenAI 生成日报
python -m src.cli --repo /path/to/your/project --provider openai

# 使用 Claude 生成日报
python -m src.cli --repo /path/to/your/project --provider claude

# 指定输出文件路径
python -m src.cli --repo /path/to/your/project --output ./my-report.md
```

### 命令行参数

| 参数 | 短参数 | 说明 | 必填 | 默认值 |
|------|--------|------|------|--------|
| --repo | -r | Git 仓库路径 | 是 | - |
| --from | -f | 开始时间 | 否 | 今天 00:00 |
| --to | -t | 结束时间 | 否 | 当前时间 |
| --provider | -p | AI 提供商 | 否 | 配置文件默认值 |
| --output | -o | 输出文件路径 | 否 | 自动生成 |
| --config | -c | 配置文件路径 | 否 | ./config/config.yaml |
| --verbose | -v | 详细输出 | 否 | False |

### 示例输出

生成的日报格式如下：

```markdown
# 工作日报

**日期：** 2024-01-15
**生成时间：** 2024-01-15 18:30:00

---

## 📋 工作概述

今天完成了用户认证模块的开发，包括登录、注册和密码重置功能。

---

## 📝 详细工作内容

### 10:30

实现用户登录功能

**修改文件：**
- src/auth/login.py
- tests/test_login.py

### 14:00

完成用户注册功能

**修改文件：**
- src/auth/register.py
- tests/test_register.py

---

## 🎯 明日计划

- 代码审查和重构
- 性能优化
- 编写文档

---

*本报告由 Daily Report Agent 自动生成*
```

## 测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_git_extractor.py

# 运行测试并显示覆盖率
pytest --cov=src
```

## 项目结构

```
daily-report-agent/
├── README.md                    # 项目说明文档
├── requirements.txt             # Python 依赖
├── setup.py                     # 安装脚本
├── config/
│   ├── config.yaml              # 默认配置
│   └── templates/
│       └── default.md.j2        # 默认日报模板
├── src/
│   ├── __init__.py
│   ├── cli.py                   # 命令行入口
│   ├── engine.py                # 核心引擎
│   ├── extractors/
│   │   ├── __init__.py
│   │   └── git_extractor.py     # Git 记录提取器
│   ├── processors/
│   │   ├── __init__.py
│   │   └── ai_processor.py      # AI 分析处理器
│   ├── generators/
│   │   ├── __init__.py
│   │   └── report_generator.py  # 报告生成器
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py              # 提供商基类
│   │   ├── openai_provider.py   # OpenAI 适配器
│   │   └── claude_provider.py   # Claude 适配器
│   └── utils/
│       ├── __init__.py
│       └── config_manager.py    # 配置管理器
└── tests/
    ├── __init__.py
    ├── test_git_extractor.py
    ├── test_ai_processor.py
    └── test_report_generator.py
```

## 扩展

### 添加新的 AI 提供商

1. 在 `src/providers/` 目录下创建新的提供商类
2. 继承 `BaseProvider` 基类
3. 实现 `chat` 和 `get_default_model` 方法
4. 在 `AIProcessor` 中注册新提供商

### 自定义日报模板

1. 在 `config/templates/` 目录下创建新的模板文件
2. 使用 Jinja2 语法编写模板
3. 在配置文件中指定模板名称

## 许可证

MIT License
