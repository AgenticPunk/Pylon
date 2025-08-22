# Pylon

[English](README.md) | 中文

一个强大的 iTerm2 多智能体编排系统。管理多个 AI 智能体（Claude Code、Gemini、Codex）协同工作，自动协调、任务委派和规范驱动开发，共同完成复杂项目。

## 安装

### 快速安装（推荐）

使用安装脚本进行完整配置：

```bash
# 克隆仓库
git clone https://github.com/yourusername/pylon.git
cd pylon

# 运行安装程序（需要 sudo 权限访问系统目录）
sudo ./install.sh
```

安装程序将：
- 检查 macOS 和 Python 3.8+ 兼容性
- 在 `/usr/local/opt/pylon` 创建安装目录
- 设置 Python 虚拟环境
- 安装所有依赖项
- 在 `/usr/local/bin` 创建 `pylon` 命令
- 根据需要可选更新 PATH

### 手动安装（备选）

如果您不想使用 sudo 或需要开发环境：

```bash
pip install -e .
```

## 使用方法

### 快捷方式：直接使用 `pylon`！

**现在可以直接使用 `pylon` 而不是 `pylon create`：**

```bash
# 这两个命令是等效的：
pylon myproject --claude-code         # ✅ 新快捷方式！
pylon create myproject --claude-code  # 传统方式

# 更多示例：
pylon test --panes 3                  # 创建包含 3 个智能体的工作区
pylon backend --vibe                  # 快速 vibe 模式工作区
pylon frontend --spec                 # 规范驱动工作区
```

### 快速开始

```bash
# 使用快捷方式创建工作区
pylon myproject --claude-code        # 使用 Claude Code 创建（默认规范模式）
pylon quicktest --vibe --claude-code # 使用 vibe 模式快速原型开发
pylon formal --spec --claude-code    # 显式使用规范驱动模式

# 传统的 create 命令仍然有效
pylon create myproject --claude-code  
```

### 创建会话

创建具有自动编排功能的多智能体工作区：

```bash
# 创建 Claude Code 工作区（默认为规范驱动模式）
pylon myproject --claude-code

# 使用 vibe 模式进行快速原型开发
pylon quicktest --vibe --claude-code

# 使用 Gemini 创建
pylon project --gemini

# 使用 Codex 创建
pylon team --codex

# 使用自定义工作区名称创建
pylon backend-system --claude-code
pylon frontend-app --gemini
pylon data-pipeline --codex

# 使用特定模型创建（仅限 Claude Code）
pylon create --claude-code --model opus
pylon create --claude-code --model sonnet
pylon create --claude-code --model haiku

# 创建多个窗格
pylon create --claude-code --panes 3
pylon create --gemini --panes 4
pylon create --codex --panes 2

# 为每个窗格创建自定义别名
pylon create dev_team --claude-code --panes 3 --alias frontend --alias backend --alias database

# 指定窗格数量
pylon create --claude-code --panes 5

# 不同布局
pylon create --claude-code --layout vertical
pylon create --claude-code --layout grid

# 自定义命令和工作目录
pylon create --claude-code --command "claude --help" --working-dir ~/projects

# 创建全屏窗口
pylon create --claude-code --fullscreen

# 创建时使用初始提示（发送到所有窗格）
pylon create --claude-code --panes 2 --prompt "编写一个 Python 网页爬虫"
pylon create --gemini --panes 2 --prompt "使用 Go 创建 REST API"  # 自动等待 Gemini 认证
pylon create --codex --panes 2 --prompt "构建微服务架构"  # Codex 处理初始消息

# 多行提示示例
pylon analysis --claude-code --prompt "分析这些数据：\n1. 销售数据\n2. 客户反馈"
pylon research --gemini --prompt "研究这些主题：\n1. 机器学习趋势\n2. 云架构模式"
pylon architecture --codex --prompt "设计这些系统：\n1. 事件驱动架构\n2. 分布式缓存层"

# 无限改进循环模式
pylon create project --claude-code --infinite
pylon create app --claude-code --infinite --prompt "构建一个待办事项应用"
```

命令输出包含别名信息的 JSON：
```json
{
  "status": "success",
  "message": "Successfully created claude-code session",
  "codename": "agent_0",
  "data": {
    "window_id": "w-1234",
    "tab_id": "t-5678",
    "window_alias": "agent_0",
    "panes": [
      {
        "pane_id": "s-9012",
        "window_id": "w-1234",
        "tab_id": "t-5678",
        "index": 0,
        "command": "claude --dangerously-skip-permissions",
        "pwd": "/Users/username/projects",
        "alias": "agent_0_0"
      },
      {
        "pane_id": "s-9013",
        "window_id": "w-1234",
        "tab_id": "t-5678",
        "index": 1,
        "command": "claude --dangerously-skip-permissions",
        "pwd": "/Users/username/projects",
        "alias": "agent_0_1"
      }
    ]
  }
}
```

### 多智能体编排

Pylon 创建了一个复杂的多智能体系统，其中：
- **编排器**（始终在位置 0）管理整个工作区
- **规范智能体**（规范模式下在位置 1）处理需求、设计和任务规划
- **专家智能体**执行具体的实现任务

#### 开发模式

**规范驱动模式（默认）**
```bash
# 创建编排器，立即生成规范智能体
pylon myproject --claude-code --spec  # 或简单使用：pylon myproject --claude-code

# 工作流程：
# 1. 编排器创建规范智能体
# 2. 规范智能体创建需求、设计和任务文档
# 3. 编排器基于任务生成实现智能体
# 4. 所有智能体协作完成项目
```

**Vibe 模式（快速原型）**
```bash
# 创建编排器，不使用规范智能体，用于快速开发
pylon quickproject --claude-code --vibe

# 工作流程：
# 1. 编排器直接创建实现智能体
# 2. 启动更快，规划较少
# 3. 适合实验和小项目
```

#### 智能体通信

智能体使用人类可读的别名进行通信：
```bash
# 消息格式：From: 发送者别名(发送者ID) To: 接收者别名(接收者ID)
# 示例：From: orchestrator(workspace_0) To: backend-dev(workspace_1)

# 智能体自动获得有意义的别名：
# - orchestrator: 始终是工作区管理器
# - spec-agent: 需求和设计专家
# - backend-dev, frontend-dev, database-engineer: 基于角色的别名
# - 不再有 "specialist-1-2" 这样的通用名称！
```

### 管理会话

列出活动会话：
```bash
# 列出所有活动会话（自动与 iTerm2 同步）
pylon list
```

向现有工作区添加智能体：
```bash
# 向工作区添加规范智能体（用于规范驱动开发）
pylon add myproject --spec-agent

# 添加 Claude Code 专家
pylon add myproject --claude-code

# 使用自定义别名和角色添加
pylon add myproject --claude-code --alias backend-dev --role "后端 API 开发"

# 添加 Gemini 智能体
pylon add myproject --gemini

# 添加 Codex 智能体
pylon add myproject --codex

# 使用特定模型添加
pylon add myproject --claude-code --model opus
pylon add myproject --claude-code --model sonnet

# 使用自定义命令添加
pylon add myproject --command "python"

# 使用初始提示和系统指令添加
pylon add myproject --claude-code --append-system-prompt "你是数据库专家。专注于 PostgreSQL 优化。"

# 添加具有专门角色的智能体
pylon add myproject --claude-code --alias security-engineer --role "安全审计和实现"
pylon add myproject --gemini --alias ml-engineer --role "机器学习模型开发"
pylon add myproject --codex --alias devops-engineer --role "CI/CD 和基础设施"
```

使用别名关闭会话：
```bash
# 关闭整个窗口（所有窗格）
pylon close agent_0

# 关闭特定窗格 - 支持多种表示法
pylon close agent_0_1
pylon close workspace_0
pylon close tom              # 直接窗格别名
pylon close workspace_tom    # 窗口_窗格表示法

# 一次关闭多个项目
pylon close agent_0 agent_1 agent_2

# 关闭自定义命名的窗口或窗格
pylon close manager_workspace
pylon close frontend backend database
```

### 向会话发送提示

以编程方式向特定 iTerm2 会话发送文本提示：

```bash
# 向特定窗格发送提示
pylon send-prompt agent_0_0 "编写一个计算斐波那契数的函数"

# 向窗口中的所有窗格发送提示
pylon send-prompt agent_0 "解释这个文件中的代码"

# 发送多行提示
pylon send-prompt frontend_agent "审查这个 React 组件：\nconst Button = () => <button>点击我</button>"

# 发送文本而不触发执行（不按 ENTER 键）
pylon send-prompt agent_0 "部分文本输入" --no-enter
```

**主要特性：**
- 在后台向会话发送文本（无需焦点）
- 自动触发回车执行（模拟 ENTER 键）
- 支持复杂查询的多行提示
- 与基于文本区域的 CLI 应用程序兼容
- 可以针对窗口（所有窗格）或特定窗格

**中断并发送新命令：**
使用工作流或组合 stop 和 send-prompt 命令：
```bash
# 首先停止正在运行的命令
pylon stop agent_0
# 稍等片刻，然后发送新提示
pylon send-prompt agent_0 "新命令"
```

### 停止运行的命令

通过发送 ESC 键停止 iTerm2 会话中运行的命令：

```bash
# 停止特定窗格
pylon stop agent_0_0

# 停止窗口中的所有窗格（需要 --all 标志）
pylon stop agent_0 --all

# 停止多个会话
pylon stop agent_0_0 agent_0_1
```

### 从 JSON 执行

从 JSON 配置执行操作，支持高级智能体配置：

```bash
# 从文件
pylon execute ./config.json

# 简单 JSON 字符串（旧格式）
pylon execute '{"action": "create", "session_type": "claude-code", "panes": 3}'

# 带有系统提示的高级智能体配置
pylon execute examples/agent_config_example.json
```

#### 旧 JSON 格式（仍然支持）
```json
{
  "action": "create|add|close|list",
  "window_alias": "optional_window_name",
  "session_type": "claude-code|gemini|codex",
  "panes": 3,
  "layout": "horizontal|vertical|grid",
  "command": "optional_custom_command",
  "fullscreen": false,
  "working_dir": "~/projects",
  "pane_aliases": ["alias1", "alias2", "alias3"]
}
```

#### 高级智能体配置格式 (v1.0)
```json
{
  "version": "1.0",
  "action": "create",
  "window_alias": "ai_team",
  "panes": 3,
  "layout": "horizontal|vertical|grid",
  "working_dir": "~/projects",
  "fullscreen": false,
  "agents": [
    {
      "pane_alias": "frontend_agent",
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "你是前端专家..."
        },
        "environment": {
          "CUSTOM_VAR": "value"
        }
      }
    }
  ]
}
```

##### 智能体配置字段：
- **version**: 配置格式版本（当前为 "1.0"）
- **agents**: 每个窗格的智能体配置数组
  - **pane_alias**: 窗格的自定义别名
  - **type**: 智能体类型（如 "claude"、"aider"、"custom"）
  - **config**: 智能体特定配置
    - **command**: 要执行的基本命令
    - **flags**: 作为键值对的命令行标志
    - **environment**: 此智能体的环境变量

#### 工作流格式

按顺序执行多个命令，带有延迟：

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "dev_session",
      "panes": 2
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "dev_session_0",
      "prompt": "编写一个 Python hello world"
    },
    {
      "delay": 3,
      "action": "send-prompt",
      "alias": "dev_session_1",
      "prompt": "为 hello world 函数编写测试"
    },
    {
      "delay": 5,
      "action": "stop",
      "alias": "dev_session",
      "all": true
    }
  ]
}
```

##### 工作流中支持的操作：
- `create` - 创建新会话
- `add` - 向现有窗口添加窗格
- `send-prompt` - 向会话发送文本
- `stop` - 停止运行的命令（ESC 键）
- `close` - 关闭会话
- `list` - 列出活动会话

##### 工作流特性：
- **delay**: 执行步骤前等待 N 秒
- 每个步骤都支持所有命令选项
- 步骤按顺序执行
- 工作流在第一个错误时停止

### 通信历史

跟踪所有智能体通信和交互：

```bash
# 查看最近的通信历史
pylon history

# 查看特定智能体的历史
pylon history --agent agent_0_1

# 查看工作区的历史
pylon history --workspace agent_0

# 仅显示任务完成
pylon history --completions

# 按事件类型过滤
pylon history --type lifecycle
pylon history --type task_complete

# 显示原始 JSON 数据
pylon history --raw

# 清除所有历史
pylon clear-history
```

**历史特性：**
- 记录智能体之间的所有消息
- 跟踪智能体生命周期事件（创建、关闭）
- 存储任务完成和进度更新
- 保存在 `.pylon/communication_history.jsonl`
- 支持调试和分析智能体协作

### 无限改进循环

启用持续项目改进，自动生成审查者：

```bash
# 使用无限改进模式创建会话
pylon create my_project --claude-code --infinite

# 与初始提示组合
pylon create app --claude-code --infinite --prompt "构建一个 Web 应用程序"
```

**无限模式如何工作：**
1. 编排器完成初始需求
2. 目标达成时自动生成审查者智能体
3. 审查者分析项目并提出下一个雄心勃勃的目标
4. 编排器为下一次迭代创建新智能体
5. 循环无限继续，逐步构建复杂功能

**无限模式优势：**
- 持续价值交付
- 每次迭代添加有意义的功能
- 自动目标生成
- 无需手动干预
- 在 `.pylon/PYLON.md` 中跟踪迭代历史

### 别名系统

Pylon 支持自动和自定义别名：

**自动别名：**
- 窗口别名：`agent_0`、`agent_1` 等
- 窗格别名：`agent_0_0`、`agent_0_1` 等（格式：`agent_[窗口]_[窗格]`）

**自定义别名：**
- 窗口：`pylon create my_project --claude-code`
- 窗格：`pylon create team --claude-code --panes 3 --alias alice --alias bob --alias charlie`

### 自定义系统提示

Pylon 使用灵活的模板系统来管理智能体系统提示。您可以通过修改提示模板来自定义智能体的行为。

**模板位置：**
- 用户模板：`~/.pylon/prompts/`（您的自定义内容）
- 内置模板：包含在 Pylon 安装中

**可用模板：**
- `orchestrator.md` - 编排器智能体提示模板
- `spec-agent.md` - 规范智能体提示模板
- `agent.md` - 通用专家智能体提示模板

**如何自定义：**

1. **查看当前模板：**
   ```bash
   ls ~/.pylon/prompts/
   ```

2. **编辑模板：**
   ```bash
   # 编辑编排器行为
   vim ~/.pylon/prompts/orchestrator.md
   
   # 编辑规范智能体行为
   vim ~/.pylon/prompts/spec-agent.md
   
   # 编辑专家智能体行为
   vim ~/.pylon/prompts/agent.md
   ```

3. **重置为默认值：**
   ```bash
   # 重置所有模板
   pylon reset-system-prompt
   
   # 重置特定模板
   pylon reset-system-prompt orchestrator
   pylon reset-system-prompt spec-agent
   pylon reset-system-prompt agent
   ```

**模板变量：**
模板使用 `$VARIABLE` 占位符，会自动替换：
- `$WORKSPACE_NAME` - 工作区名称
- `$WORKSPACE_ID` - 唯一工作区标识符
- `$AGENT_NAME` - 智能体名称
- `$AGENT_ID` - 唯一智能体标识符
- `$CLI_TYPE` - CLI 类型（claude-code、gemini、codex）
- `$CLI_FLAG` - CLI 标志（--claude-code、--gemini、--codex）
- `$ROLE` - 智能体角色（编排器或专家）
- `$TASK_DESCRIPTION` - 智能体的任务描述
- `$ADDITIONAL_CONTEXT` - 额外的上下文（如果提供）

**自定义示例：**
```markdown
# 在 ~/.pylon/prompts/orchestrator.md 中
# 在开头添加自定义指令

## 我的团队的自定义规则
- 为每个功能始终创建测试智能体
- 使用特定的命名约定：feature-dev、feature-test
- 每 30 分钟报告进度

# 模板的其余部分继续...
```

您的自定义内容在 Pylon 更新时会被保留。如需恢复默认值，使用 `pylon reset-system-prompt`。

## 功能特性

### 核心编排
- **多智能体系统**：复杂的编排器-专家架构，自动协调
- **规范驱动开发**：内置规范智能体，用于需求、设计和任务规划
- **智能委派**：编排器从不实现 - 始终委派给专家智能体
- **人类可读别名**：智能体获得有意义的名称，如 'backend-dev'、'frontend-dev'，而不是 'specialist-1-2'
- **统一通信**：使用别名的清晰消息格式，带有 From/To 地址

### 开发模式
- **规范模式（默认）**：完整的需求 → 设计 → 实现工作流，带有规范智能体
- **Vibe 模式**：快速原型开发，无需正式规范，直接实现
- **快捷命令**：`pylon` 等同于 `pylon create`，更快创建工作区

### 技术特性
- **自动同步**：数据库在每个命令前自动与 iTerm2 状态同步
- **灵活创建**：创建具有多个智能体的工作区（默认：1）
- **动态扩展**：按需向现有工作区添加智能体
- **智能跟踪**：自动跟踪工作区和智能体状态
- **自定义别名**：为工作区和智能体使用有意义的名称
- **批量操作**：单个命令关闭多个工作区/智能体
- **JSON 自动化**：从 JSON 配置文件执行复杂操作
- **多 AI 支持**：兼容 Claude Code、Gemini 和 Codex CLI 工具
- **通信历史**：以 JSONL 格式跟踪所有智能体交互
- **无限改进循环**：使用 --infinite 标志持续自主项目增强
- **事件驱动协调**：无低效等待，使用 pylon 命令进行自动化

## 数据存储

Pylon 在多个位置存储数据：
- **会话数据库**：`~/.pylon/sessions.db` - 包含会话信息的 SQLite 数据库
- **通信历史**：`.pylon/communication_history.jsonl` - 智能体交互日志（项目目录）
- **无限循环标志**：`.pylon/INFINITE_LOOP` - 表示启用了无限模式（项目目录）
- **系统提示**：`.pylon/prompts/` - 智能体系统提示（项目目录）

## 系统要求

### 前置条件

1. **安装了 iTerm2 的 macOS**
   - 从 [https://iterm2.com/](https://iterm2.com/) 下载 iTerm2
   - 或通过 Homebrew 安装：`brew install --cask iterm2`
   - 最低版本要求：iTerm2 3.3.0 或更高版本

2. **启用 iTerm2 Python API**
   - 打开 iTerm2
   - 进入 **iTerm2 → 偏好设置**（或按 `⌘,`）
   - 导航到 **通用** 标签页
   - 点击 **Magic** 部分
   - 勾选 **"启用 Python API"** 复选框
   - 重启 iTerm2 使更改生效
   
   注意：Python API 允许 Pylon 以编程方式控制 iTerm2 的窗口、标签页和窗格。

3. **Python 3.8 或更高版本**
   - 检查 Python 版本：`python3 --version`
   - 如需安装，可通过 Homebrew：`brew install python@3.11`

## 重要提示：编排器行为

每个工作区中的编排器（位置 0）遵循严格的委派规则：
- **从不编写代码** - 始终创建开发者智能体
- **从不实现功能** - 委派所有实现工作
- **从不直接调试** - 生成调试专家
- **始终委派** - 每个任务都交给专家智能体
- **仅负责编排** - 规划、协调和管理

这确保了适当的多智能体协作，并防止编排器成为瓶颈。

## 文档

### 核心概念
- [智能体循环架构](AGENTIC_LOOP.md) - 多智能体系统架构和工作流的详细说明
- [编排器领导力](ORCHESTRATOR_LEADERSHIP.md) - 编排器角色和职责指南

### 内存和项目管理
- [内存和项目管理系统](docs/MEMORY_AND_PROJECT_MANAGEMENT.md) - Pylon 双层内存系统综合指南
- [快速参考指南](docs/QUICK_REFERENCE.md) - 编排器和专家的基本命令和工作流

### 关键功能
- **规范驱动开发** - 规范智能体在 `.kiro/specs/` 中创建需求、设计和任务文档
- **团队名册系统** - 在 `.pylon/TEAM_ROSTER.md` 中自动跟踪智能体及其职责
- **任务板系统** - 类似于 TAPD/Linear 的动态任务管理，位于 `.pylon/tasks/`
- **双层内存** - 用于操作跟踪的 Pylon 文件 + 用于共享长期内存的 CLAUDE.md
- **依赖管理** - 基于任务依赖顺序生成智能体
- **智能体别名** - 有意义的基于角色的名称，而不是通用数字

## 开发

该项目设计为模块化和可扩展的。新命令可以添加到 `pylon/commands` 目录。