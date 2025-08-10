# Pylon

A modular CLI tool for managing development sessions with iTerm2. Supports Claude Code, Gemini, and Codex CLI tools for multi-agent AI orchestration.

## Installation

### Quick Install (Recommended)

Use the installation script for a complete setup:

```bash
# Clone the repository
git clone https://github.com/yourusername/pylon.git
cd pylon

# Run the installer (requires sudo for system directories)
sudo ./install.sh
```

The installer will:
- Check for macOS and Python 3.8+ compatibility
- Create installation directory at `/usr/local/opt/pylon`
- Set up a Python virtual environment
- Install all dependencies
- Create the `pylon` command in `/usr/local/bin`
- Optionally update your PATH if needed

### Manual Installation (Alternative)

If you prefer not to use sudo or want a development setup:

```bash
pip install -e .
```

## Usage

### Creating Sessions

Create iTerm2 windows with multiple panes:

```bash
# Create Claude Code session (default)
pylon create

# Create Gemini session
pylon create --gemini

# Create Codex session
pylon create --codex

# Create with custom window alias
pylon create manager_workspace --claude-code
pylon create ai_assistant --gemini
pylon create dev_team --codex

# Create with specific model (Claude Code only)
pylon create --claude-code --model opus
pylon create --claude-code --model sonnet
pylon create --claude-code --model haiku

# Create with multiple panes
pylon create --claude-code --panes 3
pylon create --gemini --panes 4
pylon create --codex --panes 2

# Create with custom aliases for each pane
pylon create dev_team --claude-code --panes 3 --alias frontend --alias backend --alias database

# Specify number of panes
pylon create --claude-code --panes 5

# Different layouts
pylon create --claude-code --layout vertical
pylon create --claude-code --layout grid

# Custom command and working directory
pylon create --claude-code --command "claude --help" --working-dir ~/projects

# Create fullscreen window
pylon create --claude-code --fullscreen

# Create with initial prompt (sent to all panes)
pylon create --claude-code --panes 2 --prompt "write a Python web scraper"
pylon create --gemini --panes 2 --prompt "create a REST API with Go"  # Auto-waits for Gemini auth
pylon create --codex --panes 2 --prompt "build a microservice architecture"  # Codex handles initial message

# Multi-line prompt example
pylon create analysis --claude-code --prompt "analyze this data:\n1. Sales figures\n2. Customer feedback"
pylon create research --gemini --prompt "research these topics:\n1. Machine learning trends\n2. Cloud architecture patterns"
pylon create architecture --codex --prompt "design these systems:\n1. Event-driven architecture\n2. Distributed caching layer"

# Infinite improvement loop mode
pylon create project --claude-code --infinite
pylon create app --claude-code --infinite --prompt "Build a todo app"
```

The command outputs JSON with session information including aliases:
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

### Managing Sessions

List active sessions:
```bash
# List all active sessions (auto-syncs with iTerm2)
pylon list
```

Add panes to existing windows:
```bash
# Add Claude Code pane to existing window
pylon add agent_0 --claude-code

# Add Gemini pane to existing window
pylon add agent_0 --gemini

# Add Codex pane to existing window
pylon add agent_0 --codex

# Add pane with specific model
pylon add agent_0 --claude-code --model opus
pylon add agent_0 --claude-code --model sonnet

# Add pane with custom command
pylon add agent_0 --command "python"

# Add to custom-named window
pylon add manager_workspace --claude-code
pylon add ai_assistant --gemini
pylon add dev_team --codex

# Add pane with initial prompt
pylon add agent_0 --claude-code --prompt "help me debug this Python function"
pylon add agent_0 --gemini --prompt "optimize this database query"
pylon add agent_0 --codex --prompt "refactor this codebase for better performance"
```

Close sessions using aliases:
```bash
# Close entire window (all panes)
pylon close agent_0

# Close specific pane - multiple notations supported
pylon close agent_0_1
pylon close workspace_0
pylon close tom              # Direct pane alias
pylon close workspace_tom    # Window_pane notation

# Close multiple items at once
pylon close agent_0 agent_1 agent_2

# Close custom-named windows or panes
pylon close manager_workspace
pylon close frontend backend database
```

### Send Prompts to Sessions

Send text prompts to specific iTerm2 sessions programmatically:

```bash
# Send prompt to a specific pane
pylon send-prompt agent_0_0 "write a function to calculate fibonacci numbers"

# Send prompt to all panes in a window
pylon send-prompt agent_0 "explain the code in this file"

# Send multi-line prompt
pylon send-prompt frontend_agent "review this React component:\nconst Button = () => <button>Click me</button>"

# Send text without triggering execution (no ENTER key)
pylon send-prompt agent_0 "partial text input" --no-enter
```

**Key Features:**
- Sends text to sessions in the background (no focus required)
- Automatically triggers execution with carriage return (simulates ENTER key)
- Supports multi-line prompts for complex queries
- Works with textarea-based CLI applications
- Can target windows (all panes) or specific panes

**To interrupt and send new command:**
Use workflow or combine stop and send-prompt commands:
```bash
# Stop running command first
pylon stop agent_0
# Wait a moment, then send new prompt
pylon send-prompt agent_0 "new command"
```

### Stop Running Commands

Stop running commands in iTerm2 sessions by sending ESC key:

```bash
# Stop a specific pane
pylon stop agent_0_0

# Stop all panes in a window (requires --all flag)
pylon stop agent_0 --all

# Stop multiple sessions
pylon stop agent_0_0 agent_0_1
```

### Execute from JSON

Execute operations from JSON configuration with support for advanced agent configurations:

```bash
# From file
pylon execute ./config.json

# Simple JSON string (legacy format)
pylon execute '{"action": "create", "session_type": "claude-code", "panes": 3}'

# Advanced agent configuration with system prompts
pylon execute examples/agent_config_example.json
```

#### Legacy JSON Format (still supported)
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

#### Advanced Agent Configuration Format (v1.0)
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
          "--system-prompt": "You are a frontend expert..."
        },
        "environment": {
          "CUSTOM_VAR": "value"
        }
      }
    }
  ]
}
```

##### Agent Configuration Fields:
- **version**: Configuration format version (currently "1.0")
- **agents**: Array of agent configurations for each pane
  - **pane_alias**: Custom alias for the pane
  - **type**: Agent type (e.g., "claude", "aider", "custom")
  - **config**: Agent-specific configuration
    - **command**: Base command to execute
    - **flags**: Command-line flags as key-value pairs
    - **environment**: Environment variables for this agent

#### Workflow Format

Execute multiple commands in sequence with delays:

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
      "prompt": "Write a Python hello world"
    },
    {
      "delay": 3,
      "action": "send-prompt",
      "alias": "dev_session_1",
      "prompt": "Write tests for the hello world function"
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

##### Supported Actions in Workflows:
- `create` - Create new sessions
- `add` - Add panes to existing windows
- `send-prompt` - Send text to sessions
- `stop` - Stop running commands (ESC key)
- `close` - Close sessions
- `list` - List active sessions

##### Workflow Features:
- **delay**: Wait N seconds before executing the step
- All command options are supported in each step
- Steps execute sequentially
- Workflow stops on first error

### Communication History

Track all agent communications and interactions:

```bash
# View recent communication history
pylon history

# View history for specific agent
pylon history --agent agent_0_1

# View history for workspace
pylon history --workspace agent_0

# Show only task completions
pylon history --completions

# Filter by event type
pylon history --type lifecycle
pylon history --type task_complete

# Show raw JSON data
pylon history --raw

# Clear all history
pylon clear-history
```

**History Features:**
- Records all messages between agents
- Tracks agent lifecycle events (creation, closure)
- Stores task completions and progress updates
- Saved in `.pylon/communication_history.jsonl`
- Enables debugging and analysis of agent collaboration

### Infinite Improvement Loop

Enable continuous project improvement with automatic reviewer spawning:

```bash
# Create session with infinite improvement mode
pylon create my_project --claude-code --infinite

# Combine with initial prompt
pylon create app --claude-code --infinite --prompt "Build a web application"
```

**How Infinite Mode Works:**
1. Orchestrator completes initial requirements
2. Automatically spawns reviewer agent when goals are met
3. Reviewer analyzes project and proposes next ambitious goal
4. Orchestrator creates new agents for next iteration
5. Cycle continues indefinitely, building progressively complex features

**Infinite Mode Benefits:**
- Continuous value delivery
- Each iteration adds meaningful features
- Automatic goal generation
- No manual intervention needed
- Tracks iteration history in `.pylon/PYLON.md`

### Alias System

Pylon supports both automatic and custom aliases:

**Automatic aliases:**
- Window aliases: `agent_0`, `agent_1`, etc.
- Pane aliases: `agent_0_0`, `agent_0_1`, etc. (format: `agent_[window]_[pane]`)

**Custom aliases:**
- Window: `pylon create my_project --claude-code`
- Panes: `pylon create team --claude-code --panes 3 --alias alice --alias bob --alias charlie`

## Features

- **Auto-sync**: Database automatically syncs with iTerm2 state before each command
- **Flexible creation**: Create windows with 1 or more panes (default: 1)
- **Dynamic expansion**: Add panes to existing windows on demand
- **Smart tracking**: Tracks window and pane status automatically
- **Custom aliases**: Use meaningful names instead of generic agent_0
- **Smart indexing**: Window numbers reset to 0 when all windows are closed
- **Grid layout fix**: Correctly creates the requested number of panes in grid layout
- **Batch operations**: Close multiple windows/panes in a single command
- **JSON automation**: Execute complex operations from JSON configuration files
- **iTerm2 naming**: Window titles and session names reflect your custom aliases
- **Flexible close syntax**: Support for window_pane notation (e.g., workspace_tom)
- **Multi-AI support**: Compatible with Claude Code, Gemini, and Codex CLI tools
- **Communication history**: Track all agent interactions in JSONL format
- **Infinite improvement loop**: Continuous autonomous project enhancement with --infinite flag
- **Event-driven coordination**: No inefficient waiting, uses pylon commands for automation

## Data Storage

Pylon stores data in multiple locations:
- **Session database**: `~/.pylon/sessions.db` - SQLite database with session information
- **Communication history**: `.pylon/communication_history.jsonl` - Agent interaction logs (project directory)
- **Infinite loop flag**: `.pylon/INFINITE_LOOP` - Indicates infinite mode is enabled (project directory)
- **System prompts**: `.pylon/prompts/` - Agent system prompts (project directory)

## Requirements

- macOS with iTerm2 installed
- iTerm2 Python API enabled (iTerm2 → Preferences → General → Magic → Enable Python API)
- Python 3.8+

## Documentation

### Core Concepts
- [Agentic Loop Architecture](AGENTIC_LOOP.md) - Detailed explanation of the multi-agent system's architecture and workflow
- [Orchestrator Leadership](ORCHESTRATOR_LEADERSHIP.md) - Guide to the orchestrator's role and responsibilities

### Memory and Project Management
- [Memory and Project Management System](docs/MEMORY_AND_PROJECT_MANAGEMENT.md) - Comprehensive guide to Pylon's two-layer memory system
- [Quick Reference Guide](docs/QUICK_REFERENCE.md) - Essential commands and workflows for orchestrators and specialists

### Key Features
- **Team Roster System** - Automatic tracking of agents and their responsibilities in `.pylon/TEAM_ROSTER.md`
- **Task Board System** - Dynamic task management similar to TAPD/Linear in `.pylon/tasks/`
- **Two-Layer Memory** - Pylon files for operational tracking + CLAUDE.md for shared long-term memory
- **Dependency Management** - Sequential agent spawning based on task dependencies

## Development

This project is designed to be modular and extensible. New commands can be added to the `pylon/commands` directory.