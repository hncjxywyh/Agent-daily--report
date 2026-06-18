# 快速开始指南

## 1. 安装依赖

```bash
pip install -r requirements.txt
```

## 2. 配置 API Key

### 使用 DeepSeek（默认）

```bash
# Windows
set DEEPSEEK_API_KEY=your-deepseek-api-key

# Linux/Mac
export DEEPSEEK_API_KEY="your-deepseek-api-key"
```

### 使用 OpenAI

```bash
# Windows
set OPENAI_API_KEY=your-openai-api-key

# Linux/Mac
export OPENAI_API_KEY="your-openai-api-key"
```

### 使用 Claude

```bash
# Windows
set ANTHROPIC_API_KEY=your-anthropic-api-key

# Linux/Mac
export ANTHROPIC_API_KEY="your-anthropic-api-key"
```

## 3. 生成日报

### 基本用法

```bash
# 生成今天的日报
python -m src.cli --repo /path/to/your/project

# 生成指定日期的日报
python -m src.cli --repo /path/to/your/project --from 2024-01-15 --to 2024-01-16
```

### 指定 AI 提供商

```bash
# 使用 DeepSeek
python -m src.cli --repo /path/to/your/project --provider deepseek

# 使用 OpenAI
python -m src.cli --repo /path/to/your/project --provider openai

# 使用 Claude
python -m src.cli --repo /path/to/your/project --provider claude
```

### 指定输出路径

```bash
python -m src.cli --repo /path/to/your/project --output ./my-report.md
```

## 4. 查看帮助

```bash
python -m src.cli --help
```

## 5. 运行测试

```bash
pytest
```

## 示例输出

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

## 故障排除

### 问题：找不到模块

```bash
ModuleNotFoundError: No module named 'src'
```

**解决方案：** 确保在项目根目录运行命令。

### 问题：API Key 错误

```bash
ValueError: DeepSeek API key is required
```

**解决方案：** 检查环境变量是否正确设置。

### 问题：Git 仓库无效

```bash
ValueError: Not a valid Git repository
```

**解决方案：** 检查仓库路径是否正确，确保是 Git 仓库。

## 高级配置

编辑 `config/config.yaml` 文件来自定义配置：

```yaml
ai:
  default_provider: deepseek
  providers:
    deepseek:
      api_key: ${DEEPSEEK_API_KEY}
      model: deepseek-chat
      temperature: 0.7
      max_tokens: 2000

report:
  template: default
  output_dir: ./reports
  filename_pattern: "daily-report-{date}.md"
```

## 更多信息

- [完整文档](README.md)
- [示例脚本](example.sh)
