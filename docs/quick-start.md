# 快速开始

本指南将帮助您快速安装和使用 Pylon - 一个强大的 iTerm2 会话管理工具。

## 系统要求

- macOS 操作系统
- iTerm2（最新版本）
- Python 3.8 或更高版本
- pip 包管理器

## 安装步骤

### 1. 启用 iTerm2 Python API

首先需要在 iTerm2 中启用 Python API：

1. 打开 iTerm2
2. 进入菜单：iTerm2 → Preferences → General → Magic
3. 勾选 "Enable Python API"
4. 重启 iTerm2

### 2. 克隆项目

```bash
git clone <repository-url>
cd iterm-sdk
```

### 3. 安装 Pylon

使用开发模式安装：

```bash
pip install -e .
```

这将安装 Pylon 及其所有依赖项。

## 基本使用

### 创建第一个会话

创建一个默认的 Claude Code 会话：

```bash
# 最简单的用法 - 创建单窗格 Claude Code 会话
pylon create

# 创建多窗格会话
pylon create --panes 3

# 创建 Gemini 会话
pylon create --gemini --panes 2

# 使用自定义窗口别名
pylon create my_project --panes 2
pylon create ai_assistant --gemini --panes 3
```

输出示例：
```json
{
  "status": "success",
  "message": "Successfully created claude-code session",
  "codename": "agent_0",
  "data": {
    "window_alias": "agent_0",
    "panes": [
      {"alias": "agent_0_0", "pwd": "/Users/you/projects"},
      {"alias": "agent_0_1", "pwd": "/Users/you/projects"},
      {"alias": "agent_0_2", "pwd": "/Users/you/projects"}
    ]
  }
}
```

### 发送提示到会话

向刚创建的会话发送初始提示：

```bash
# 向特定窗格发送提示
pylon send-prompt agent_0_0 "help me build a REST API"

# 向窗口的所有窗格发送提示
pylon send-prompt agent_0 "analyze this codebase"
```

或者在创建时直接发送提示：

```bash
pylon create --panes 2 --prompt "write a Python web scraper"
```

### 查看活动会话

```bash
pylon list
```

### 管理运行中的命令

停止正在运行的命令：

```bash
# 停止特定窗格
pylon stop agent_0_0

# 停止窗口中的所有窗格
pylon stop agent_0 --all
```

### 向现有窗口添加窗格

```bash
# 添加一个新的 Claude Code 窗格
pylon add agent_0 --claude-code

# 添加一个新的 Gemini 窗格
pylon add agent_0 --gemini

# 添加窗格并发送初始提示
pylon add agent_0 --claude-code --prompt "help me debug this function"
pylon add agent_0 --gemini --prompt "optimize this algorithm"
```

### 关闭会话

关闭整个窗口：
```bash
pylon close agent_0
```

关闭特定窗格：
```bash
pylon close agent_0_1
```

## 常用选项

### 默认行为

Pylon 现在具有智能默认值：
- **会话类型**: 默认为 Claude Code（无需 --claude-code）
- **工作目录**: 默认为当前目录（无需指定 --working-dir）
- **窗格数量**: 默认为 1 个窗格
- **支持多种 AI 工具**: Claude Code 和 Gemini

### 自定义别名

使用有意义的名称而不是自动生成的别名：

```bash
# 窗口别名
pylon create my_project --panes 3

# 每个窗格的别名
pylon create team --panes 3 --alias alice --alias bob --alias charlie
```

### 选择布局

垂直布局：
```bash
pylon create --layout vertical --panes 3
```

网格布局（适合多窗格）：
```bash
pylon create --layout grid --panes 6
```

### 全屏模式

```bash
pylon create --fullscreen
```

### 指定工作目录

```bash
pylon create --working-dir ~/my-project
```

### 自定义命令

运行自定义命令而不是默认的 Claude：
```bash
pylon create --command "python" --panes 2
```

## 实际使用案例

### 案例 1：AI 辅助开发

创建一个专门的开发团队：

```bash
# 创建混合 AI 开发团队
pylon create dev_team --panes 3 --alias frontend --alias backend --alias database

# 创建 Gemini 团队进行代码审查
pylon create review_team --gemini --panes 2 --alias security_review --alias performance_review

# 给每个成员分配任务
pylon send-prompt frontend "create a React component for user authentication"
pylon send-prompt backend "implement REST API endpoints for user management"
pylon send-prompt database "design the user and session database schema"
pylon send-prompt security_review "analyze the authentication flow for vulnerabilities"
pylon send-prompt performance_review "identify performance bottlenecks in the API"
```

### 案例 2：自动化工作流

使用 JSON 配置创建复杂的工作流：

```bash
# 创建工作流文件 workflow.json
cat > workflow.json << 'EOF'
{
  "workflow": [
    {"action": "create", "window_alias": "project", "panes": 2},
    {"delay": 2, "action": "send-prompt", "alias": "project_0", "prompt": "analyze requirements.md"},
    {"delay": 3, "action": "send-prompt", "alias": "project_1", "prompt": "write unit tests"}
  ]
}
EOF

# 执行工作流
pylon execute workflow.json
```

### 案例 3：调试会话

创建调试环境并控制执行：

```bash
# 创建调试会话
pylon create debug --prompt "import pdb; pdb.set_trace()"

# 运行一段时间后停止
sleep 10
pylon stop debug_0

# 发送新的调试命令
pylon send-prompt debug_0 "print(locals())"
```

### 案例 4：批量操作

管理多个会话：

```bash
# 创建多个项目会话
pylon create frontend_proj --panes 2
pylon create backend_proj --panes 2
pylon create mobile_proj --panes 2

# 向所有项目发送相同的指令
for proj in frontend_proj backend_proj mobile_proj; do
  pylon send-prompt $proj "run linting and tests"
done

# 列出所有会话
pylon list

# 关闭所有项目
pylon close frontend_proj backend_proj mobile_proj
```

## 故障排除

### 常见问题

1. **"iTerm2 Python API not enabled" 错误**
   - 确保已按照上述步骤启用 Python API
   - 重启 iTerm2

2. **"Connection refused" 错误**
   - 确保 iTerm2 正在运行
   - 检查 iTerm2 是否是最新版本

3. **会话创建后立即关闭**
   - 检查命令是否正确
   - 确认 `claude` 命令已安装并可用

### 获取帮助

查看命令帮助：
```bash
pylon --help
pylon create --help
pylon add --help
pylon close --help
pylon list --help
pylon send-prompt --help
pylon stop --help
pylon execute --help
```

## 下一步

- 阅读[架构设计](./architecture.md)了解系统工作原理
- 查看[命令参考](./commands.md)了解所有可用选项
- 探索[工作流指南](./workflows.md)学习高级自动化技巧
- 查看[API 参考](./api-reference.md)了解编程接口
- 学习[开发指南](./development.md)来扩展 Pylon