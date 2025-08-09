# 命令参考

本文档详细介绍 Pylon 的所有可用命令及其选项。

## 命令概览

```bash
pylon [OPTIONS] COMMAND [ARGS]...
```

### 全局选项

- `--version`: 显示版本信息
- `--help`: 显示帮助信息

### 可用命令

- `create`: 创建新的 iTerm2 会话
- `add`: 向现有窗口添加窗格
- `close`: 关闭窗口或窗格
- `list`: 列出所有活动会话
- `send-prompt`: 向会话发送文本提示
- `stop`: 停止会话中正在运行的命令
- `execute`: 从 JSON 配置执行操作

## create 命令

创建新的 iTerm2 会话窗口。

### 语法

```bash
pylon create [OPTIONS]
```

### 选项

#### --claude-code
- **类型**: 标志
- **说明**: 创建 Claude Code 会话
- **示例**: `pylon create --claude-code`

#### --gemini
- **类型**: 标志
- **说明**: 创建 Gemini 会话
- **示例**: `pylon create --gemini`
- **注意**: Gemini 会话启动时需要约 6 秒的认证时间。使用 `--prompt` 标志时会自动处理此延迟。

#### --panes, -p
- **类型**: 整数
- **默认值**: 3
- **说明**: 要创建的窗格数量
- **示例**: `pylon create --claude-code --panes 5`

#### --layout, -l
- **类型**: 选择 [horizontal|vertical|grid]
- **默认值**: horizontal
- **说明**: 窗格布局方式
- **示例**: `pylon create --claude-code --layout grid`

#### --command, -c
- **类型**: 字符串
- **默认值**: 
  - Claude Code: `claude --dangerously-skip-permissions`
  - Gemini: `gemini`
- **说明**: 在每个窗格中运行的命令
- **示例**: 
  - `pylon create --claude-code --command "claude --system-prompt 'You are a Python expert'"`
  - `pylon create --gemini --command "gemini --model gemini-pro"`

#### --fullscreen, -f
- **类型**: 标志
- **说明**: 将窗口最大化到全屏
- **示例**: `pylon create --claude-code --fullscreen`

#### --working-dir, -d
- **类型**: 路径
- **默认值**: 当前终端的工作目录
- **说明**: 会话的工作目录
- **示例**: `pylon create --claude-code --working-dir ~/projects`

#### --alias, -a
- **类型**: 字符串（可多次使用）
- **说明**: 为每个窗格指定自定义别名
- **示例**: `pylon create --claude-code --panes 3 --alias frontend --alias backend --alias database`

#### --prompt
- **类型**: 字符串
- **说明**: 创建后发送到所有窗格的初始提示
- **示例**: `pylon create --claude-code --prompt "write a Python web scraper"`

#### WINDOW_ALIAS
- **类型**: 位置参数（可选）
- **说明**: 窗口的自定义别名
- **示例**: `pylon create my_project --claude-code`

### 完整示例

```bash
# 基本使用（默认创建 Claude Code 会话）
pylon create

# 创建 Gemini 会话
pylon create --gemini

# 自定义窗口别名
pylon create my_project
pylon create ai_chat --gemini

# 创建 5 个窗格的垂直布局
pylon create --panes 5 --layout vertical
pylon create --gemini --panes 4 --layout grid

# 全屏网格布局，自定义命令
pylon create --layout grid --panes 6 --fullscreen --command "ipython"

# 指定工作目录
pylon create --working-dir ~/my-project --panes 4

# 带自定义别名的多窗格
pylon create team --panes 3 --alias alice --alias bob --alias charlie

# 创建并发送初始提示
pylon create --panes 2 --prompt "analyze the codebase and suggest improvements"
```

### 输出格式

成功时返回 JSON：

```json
{
  "status": "success",
  "message": "Successfully created claude-code session",
  "codename": "agent_0",
  "data": {
    "window_id": "w-ABC123",
    "tab_id": "t-DEF456",
    "window_alias": "agent_0",
    "panes": [
      {
        "pane_id": "s-GHI789",
        "window_id": "w-ABC123",
        "tab_id": "t-DEF456",
        "index": 0,
        "command": "claude --dangerously-skip-permissions",
        "pwd": "/Users/username/projects",
        "alias": "agent_0_0"
      }
    ]
  }
}
```

失败时返回 JSON：

```json
{
  "status": "error",
  "message": "错误描述"
}
```

## close 命令

关闭窗口或窗格。

### 语法

```bash
pylon close ALIAS
```

### 参数

#### ALIAS
- **类型**: 字符串
- **必需**: 是
- **说明**: 窗口或窗格的别名
- **格式**: 
  - 窗口: `agent_0`, `agent_1` 等
  - 窗格: `agent_0_0`, `agent_0_1` 等

### 示例

```bash
# 关闭整个窗口（所有窗格）
pylon close agent_0

# 关闭特定窗格
pylon close agent_0_2
```

### 输出格式

关闭窗格时：

```json
{
  "status": "success",
  "message": "Successfully closed agent_0_1",
  "data": {
    "type": "pane",
    "alias": "agent_0_1",
    "status": "closed",
    "pane_id": "s-ABC123"
  }
}
```

关闭窗口时：

```json
{
  "status": "success",
  "message": "Successfully closed agent_0",
  "data": {
    "type": "window",
    "alias": "agent_0",
    "closed_panes": ["agent_0_0", "agent_0_1", "agent_0_2"]
  }
}
```

错误时：

```json
{
  "status": "error",
  "message": "No active pane found with alias: agent_0_5"
}
```

## list 命令

列出所有活动会话。

### 语法

```bash
pylon list [OPTIONS]
```

### 选项

#### --sync
- **类型**: 标志
- **说明**: 与 iTerm2 同步后再列出（功能开发中）
- **示例**: `pylon list --sync`

### 示例

```bash
# 列出所有活动会话
pylon list

# 同步后列出（即将推出）
pylon list --sync
```

### 输出格式

```json
{
  "status": "success",
  "message": "Found 2 active session(s)",
  "data": [
    {
      "window_alias": "agent_0",
      "window_id": "w-ABC123",
      "created_at": "2024-01-15 10:30:00",
      "panes": [
        {
          "alias": "agent_0_0",
          "pane_id": "s-DEF456",
          "command": "claude --dangerously-skip-permissions",
          "pwd": "/Users/username/projects"
        },
        {
          "alias": "agent_0_1",
          "pane_id": "s-GHI789",
          "command": "claude --dangerously-skip-permissions",
          "pwd": "/Users/username/projects"
        }
      ]
    },
    {
      "window_alias": "agent_1",
      "window_id": "w-JKL012",
      "created_at": "2024-01-15 11:00:00",
      "panes": [
        {
          "alias": "agent_1_0",
          "pane_id": "s-MNO345",
          "command": "python",
          "pwd": "/Users/username/another-project"
        }
      ]
    }
  ]
}
```

## add 命令

向现有窗口添加新的窗格。

### 语法

```bash
pylon add WINDOW_ALIAS [OPTIONS]
```

### 参数

#### WINDOW_ALIAS
- **类型**: 字符串
- **必需**: 是
- **说明**: 要添加窗格的窗口别名
- **示例**: `agent_0`, `my_project` 等

### 选项

#### --claude-code
- **类型**: 标志
- **说明**: 创建 Claude Code 会话
- **示例**: `pylon add agent_0 --claude-code`

#### --gemini
- **类型**: 标志
- **说明**: 创建 Gemini 会话
- **示例**: `pylon add agent_0 --gemini`
- **注意**: Gemini 会话启动时需要约 6 秒的认证时间。使用 `--prompt` 标志时会自动处理此延迟。

#### --command, -c
- **类型**: 字符串
- **默认值**: 
  - Claude Code: `claude --dangerously-skip-permissions`
  - Gemini: `gemini`
- **说明**: 在新窗格中运行的命令
- **示例**: `pylon add agent_0 --command "python"`

#### --working-dir, -d
- **类型**: 路径
- **默认值**: 当前终端的工作目录
- **说明**: 新窗格的工作目录
- **示例**: `pylon add agent_0 --working-dir ~/projects/backend`

#### --prompt
- **类型**: 字符串
- **说明**: 创建后发送到新窗格的初始提示
- **示例**: `pylon add agent_0 --claude-code --prompt "implement the login feature"`

### 示例

```bash
# 添加 Claude Code 窗格到现有窗口
pylon add agent_0 --claude-code

# 添加 Gemini 窗格到现有窗口
pylon add agent_0 --gemini

# 添加自定义命令窗格
pylon add my_project --command "ipython"

# 添加窗格并发送初始提示
pylon add frontend_team --claude-code --prompt "create a responsive navigation bar"
pylon add backend_team --gemini --prompt "implement a GraphQL API"

# 指定工作目录
pylon add backend_team --command "node" --working-dir ~/api-server
```

### 输出格式

成功时返回 JSON：

```json
{
  "status": "success",
  "message": "Successfully added pane to agent_0",
  "data": {
    "pane_id": "s-XYZ789",
    "window_id": "w-ABC123",
    "tab_id": "t-DEF456",
    "index": 3,
    "command": "claude --dangerously-skip-permissions",
    "pwd": "/Users/username/projects",
    "alias": "agent_0_3"
  }
}
```

## send-prompt 命令

向指定的 iTerm2 会话发送文本并自动执行。

### 语法

```bash
pylon send-prompt ALIAS PROMPT_TEXT [OPTIONS]
```

### 参数

#### ALIAS
- **类型**: 字符串
- **必需**: 是
- **说明**: 窗口或窗格的别名
- **格式**: 
  - 窗口: `agent_0`（发送到所有窗格）
  - 窗格: `agent_0_0`（发送到特定窗格）

#### PROMPT_TEXT
- **类型**: 字符串
- **必需**: 是
- **说明**: 要发送的文本内容
- **示例**: `"write a hello world function"`

### 选项

#### --no-enter
- **类型**: 标志
- **说明**: 发送文本但不触发执行（不发送 ENTER 键）
- **示例**: `pylon send-prompt agent_0 "partial input" --no-enter`

### 特性

- **后台发送**: 无需聚焦窗口即可发送文本
- **自动执行**: 默认发送回车键（\r）触发执行
- **多行支持**: 支持包含换行符的复杂提示
- **批量发送**: 可向窗口的所有窗格发送
- **适用于文本框**: 兼容多行输入界面

### 示例

```bash
# 向特定窗格发送提示
pylon send-prompt agent_0_0 "analyze this Python code for security vulnerabilities"

# 向窗口的所有窗格发送
pylon send-prompt agent_0 "implement unit tests for the User model"

# 发送多行提示
pylon send-prompt backend_agent "review this API endpoint:
def get_user(id):
    return User.query.get(id)"

# 发送文本但不执行
pylon send-prompt frontend_dev "const Component = " --no-enter

# 使用自定义别名
pylon send-prompt alice "debug the authentication flow"
```

### 输出格式

成功时返回 JSON：

```json
{
  "status": "success",
  "message": "Prompt sent to agent_0_0"
}
```

向窗口发送时：

```json
{
  "status": "success",
  "message": "Prompt sent to 3 panes in window agent_0"
}
```

## stop 命令

向会话发送 ESC 键以停止正在运行的命令。

### 语法

```bash
pylon stop ALIAS [ALIAS ...] [OPTIONS]
```

### 参数

#### ALIAS
- **类型**: 字符串（可多个）
- **必需**: 至少一个
- **说明**: 窗口或窗格的别名
- **示例**: `agent_0`, `agent_0_0`, `frontend` 等

### 选项

#### --all
- **类型**: 标志
- **说明**: 停止窗口中的所有窗格（仅在指定窗口别名时有效）
- **示例**: `pylon stop agent_0 --all`

### 功能

- 发送 ESC 键（ASCII 27，\x1b）
- 中断正在运行的进程
- 退出交互式提示
- 取消未完成的操作

### 示例

```bash
# 停止单个窗格
pylon stop agent_0_0

# 停止多个窗格
pylon stop agent_0_0 agent_0_1 frontend backend

# 停止窗口中的所有窗格
pylon stop agent_0 --all

# 使用自定义别名
pylon stop data_processor
```

### 输出格式

停止单个会话：

```json
{
  "status": "success",
  "message": "Sent stop signal to agent_0_0"
}
```

停止多个会话：

```json
{
  "status": "success",
  "message": "Sent stop signal to 3 session(s)"
}
```

使用 --all 标志：

```json
{
  "status": "success",
  "message": "Sent stop signal to all panes in window agent_0"
}
```

### 工作流集成

配合 send-prompt 使用以中断并发送新命令：

```bash
# 方法 1：手动延迟
pylon stop agent_0
sleep 1
pylon send-prompt agent_0 "new command"

# 方法 2：使用工作流（推荐）
pylon execute workflow.json
```

工作流示例：

```json
{
  "workflow": [
    {"action": "stop", "alias": "agent_0"},
    {"delay": 1, "action": "send-prompt", "alias": "agent_0", "prompt": "new task"}
  ]
}
```

## execute 命令

从 JSON 配置文件或字符串执行操作，支持高级代理配置和工作流。

### 语法

```bash
pylon execute CONFIG
```

### 参数

#### CONFIG
- **类型**: 文件路径或 JSON 字符串
- **必需**: 是
- **说明**: JSON 配置文件路径或内联 JSON 字符串
- **示例**: 
  - 文件: `./config.json`
  - 字符串: `'{"action": "create", "panes": 2}'`

### 配置格式

#### 1. 传统格式

```json
{
  "action": "create|add|close|list|send-prompt|stop",
  "window_alias": "optional_name",
  "session_type": "claude-code",
  "panes": 3,
  "layout": "horizontal|vertical|grid",
  "command": "custom command",
  "fullscreen": false,
  "working_dir": "~/projects",
  "pane_aliases": ["alias1", "alias2", "alias3"],
  "prompt": "initial prompt text"
}
```

#### 2. 高级代理配置格式 (v1.0)

```json
{
  "version": "1.0",
  "action": "create",
  "window_alias": "ai_team",
  "panes": 3,
  "layout": "horizontal",
  "working_dir": "~/projects",
  "agents": [
    {
      "pane_alias": "frontend",
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "You are a React expert..."
        },
        "environment": {
          "NODE_ENV": "development"
        }
      }
    }
  ]
}
```

#### 3. 工作流格式

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "project",
      "panes": 2
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "project_0",
      "prompt": "implement authentication"
    },
    {
      "delay": 3,
      "action": "stop",
      "alias": "project",
      "all": true
    }
  ]
}
```

### 支持的操作

- **create**: 创建新会话
- **add**: 添加窗格到现有窗口
- **close**: 关闭会话
- **list**: 列出活动会话
- **send-prompt**: 发送文本到会话
- **stop**: 停止运行的命令

### 工作流特性

- **delay**: 步骤间延迟（秒）
- **顺序执行**: 按顺序执行每个步骤
- **错误处理**: 遇错即停
- **完整参数支持**: 每个步骤支持相应命令的所有参数

### 示例

```bash
# 从文件执行
pylon execute ./examples/specialized_agents.json

# 简单内联配置
pylon execute '{"action": "create", "panes": 2}'

# 高级代理配置
pylon execute '{
  "version": "1.0",
  "action": "create",
  "agents": [{
    "type": "claude",
    "config": {
      "flags": {
        "--system-prompt": "You are a Python expert"
      }
    }
  }]
}'

# 执行工作流
pylon execute examples/workflow_example.json
```

### 输出格式

每个操作返回相应命令的标准输出格式。工作流返回最后一个成功步骤的输出。

错误时：

```json
{
  "status": "error",
  "message": "Step 3 failed: No active pane found with alias: invalid_alias"
}
```

## 使用技巧

### 1. 使用 jq 处理 JSON 输出

```bash
# 获取窗口别名
pylon create --claude-code | jq -r '.codename'

# 列出所有窗格别名
pylon list | jq -r '.data[].panes[].alias'

# 统计活动窗格数
pylon list | jq '.data[].panes | length' | paste -sd+ - | bc
```

### 2. 脚本自动化

```bash
#!/bin/bash
# 创建会话并保存信息
SESSION_INFO=$(pylon create --claude-code --panes 4)
CODENAME=$(echo $SESSION_INFO | jq -r '.codename')

# 执行一些操作...

# 完成后关闭会话
pylon close $CODENAME
```

### 3. 批量操作

```bash
# 关闭所有窗口
pylon list | jq -r '.data[].window_alias' | xargs -I {} pylon close {}
```

## 错误处理

所有命令在出错时都会：
1. 返回非零退出码
2. 输出 JSON 格式的错误信息
3. 错误信息包含具体的错误描述

常见错误：
- 找不到指定的别名
- iTerm2 未运行或 API 未启用
- 参数验证失败
- 数据库操作失败

## 最佳实践

1. **使用有意义的工作目录**：始终指定 `--working-dir` 以便管理不同项目
2. **选择合适的布局**：少量窗格用 horizontal，多窗格用 grid
3. **定期清理**：使用 `pylon list` 查看并关闭不需要的会话
4. **脚本集成**：利用 JSON 输出进行自动化管理