#!/bin/bash

# Daily Report Agent 使用示例

# 设置 DeepSeek API Key (请替换为你的 API Key)
export DEEPSEEK_API_KEY="your-deepseek-api-key"

# 示例 1: 生成今天的日报
echo "示例 1: 生成今天的日报"
echo "python -m src.cli --repo /path/to/your/project"
echo ""

# 示例 2: 生成指定日期的日报
echo "示例 2: 生成指定日期的日报"
echo "python -m src.cli --repo /path/to/your/project --from 2024-01-15 --to 2024-01-16"
echo ""

# 示例 3: 使用不同的 AI 提供商
echo "示例 3: 使用不同的 AI 提供商"
echo "python -m src.cli --repo /path/to/your/project --provider deepseek"
echo "python -m src.cli --repo /path/to/your/project --provider openai"
echo "python -m src.cli --repo /path/to/your/project --provider claude"
echo ""

# 示例 4: 指定输出文件路径
echo "示例 4: 指定输出文件路径"
echo "python -m src.cli --repo /path/to/your/project --output ./my-report.md"
echo ""

# 示例 5: 使用自定义配置文件
echo "示例 5: 使用自定义配置文件"
echo "python -m src.cli --repo /path/to/your/project --config ./my-config.yaml"
echo ""

echo "运行实际命令请取消注释并修改仓库路径"
# python -m src.cli --repo /path/to/your/project
