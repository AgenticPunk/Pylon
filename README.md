# Pylon

English | [中文](README_CN.md)

A powerful multi-agent orchestration system for iTerm2. Manage teams of AI agents (Claude Code, Gemini, Codex) working together on complex projects with automatic coordination, task delegation, and spec-driven development.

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

### Quick Shortcut: Just use `pylon`!

**You can now use `pylon` directly instead of `pylon create`:**

```bash
# These are equivalent:
pylon myproject --claude-code         # ✅ New shortcut!
pylon create myproject --claude-code  # Traditional way

# More examples:
pylon test --panes 3                  # Creates workspace with 3 agents
pylon backend --vibe                  # Quick vibe mode workspace
pylon frontend --spec                 # Spec-driven workspace
```

### Quick Start

```bash
# Create workspaces using the shortcut
pylon myproject --claude-code        # Create with Claude Code (spec mode by default)
pylon quicktest --vibe --claude-code # Create in vibe mode for rapid prototyping
pylon formal --spec --claude-code    # Explicitly use spec-driven mode

# Traditional create command still works
pylon create myproject --claude-code  
```

### Creating Sessions

Create multi-agent workspaces with automatic orchestration:

```bash
# Create Claude Code workspace (default is spec-driven mode)
pylon myproject --claude-code

# Create in vibe mode for quick prototyping
pylon quicktest --vibe --claude-code

# Create with Gemini
pylon project --gemini

# Create with Codex
pylon team --codex

# Create with custom workspace names
pylon backend-system --claude-code
pylon frontend-app --gemini
pylon data-pipeline --codex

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
pylon analysis --claude-code --prompt "analyze this data:\n1. Sales figures\n2. Customer feedback"
pylon research --gemini --prompt "research these topics:\n1. Machine learning trends\n2. Cloud architecture patterns"
pylon architecture --codex --prompt "design these systems:\n1. Event-driven architecture\n2. Distributed caching layer"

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

### Multi-Agent Orchestration

Pylon creates a sophisticated multi-agent system where:
- **Orchestrator** (always position 0) manages the entire workspace
- **Spec-Agent** (position 1 in spec mode) handles requirements, design, and task planning
- **Specialist Agents** execute specific implementation tasks

#### Development Modes

**Spec-Driven Mode (Default)**
```bash
# Creates orchestrator who immediately spawns spec-agent
pylon myproject --claude-code --spec  # or just: pylon myproject --claude-code

# Workflow:
# 1. Orchestrator creates spec-agent
# 2. Spec-agent creates requirements, design, and task documents
# 3. Orchestrator spawns implementation agents based on tasks
# 4. All agents collaborate to complete the project
```

**Vibe Mode (Quick Prototyping)**
```bash
# Creates orchestrator without spec-agent for rapid development
pylon quickproject --claude-code --vibe

# Workflow:
# 1. Orchestrator directly creates implementation agents
# 2. Faster start, less formal planning
# 3. Good for experiments and small projects
```

#### Agent Communication

Agents communicate using human-readable aliases:
```bash
# Message format: From: sender-alias(sender-id) To: recipient-alias(recipient-id)
# Example: From: orchestrator(workspace_0) To: backend-dev(workspace_1)

# Agents automatically get meaningful aliases:
# - orchestrator: Always the workspace manager
# - spec-agent: Requirements and design specialist
# - backend-dev, frontend-dev, database-engineer: Role-based aliases
# - No more "specialist-1-2" generic names!
```

### Managing Sessions

List active sessions:
```bash
# List all active sessions (auto-syncs with iTerm2)
pylon list
```

Add agents to existing workspaces:
```bash
# Add spec-agent to workspace (for spec-driven development)
pylon add myproject --spec-agent

# Add Claude Code specialist
pylon add myproject --claude-code

# Add with custom alias and role
pylon add myproject --claude-code --alias backend-dev --role "Backend API development"

# Add Gemini agent
pylon add myproject --gemini

# Add Codex agent
pylon add myproject --codex

# Add with specific model
pylon add myproject --claude-code --model opus
pylon add myproject --claude-code --model sonnet

# Add with custom command
pylon add myproject --command "python"

# Add with initial prompt and system instructions
pylon add myproject --claude-code --append-system-prompt "You are a database expert. Focus on PostgreSQL optimization."

# Add agents with specialized roles
pylon add myproject --claude-code --alias security-engineer --role "Security auditing and implementation"
pylon add myproject --gemini --alias ml-engineer --role "Machine learning model development"
pylon add myproject --codex --alias devops-engineer --role "CI/CD and infrastructure"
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

### Customizing System Prompts

Pylon uses a flexible templating system for agent system prompts. You can customize how agents behave by modifying prompt templates.

**Template Locations:**
- User templates: `~/.pylon/prompts/` (your customizations)
- Built-in templates: Included with Pylon installation

**Available Templates:**
- `orchestrator.md` - Orchestrator agent prompt template
- `spec-agent.md` - Spec-agent prompt template  
- `agent.md` - General specialist agent prompt template

**How to Customize:**

1. **View current templates:**
   ```bash
   ls ~/.pylon/prompts/
   ```

2. **Edit a template:**
   ```bash
   # Edit orchestrator behavior
   vim ~/.pylon/prompts/orchestrator.md
   
   # Edit spec-agent behavior
   vim ~/.pylon/prompts/spec-agent.md
   
   # Edit specialist agent behavior
   vim ~/.pylon/prompts/agent.md
   ```

3. **Reset to defaults:**
   ```bash
   # Reset all templates
   pylon reset-system-prompt
   
   # Reset specific template
   pylon reset-system-prompt orchestrator
   pylon reset-system-prompt spec-agent
   pylon reset-system-prompt agent
   ```

**Template Variables:**
Templates use `$VARIABLE` placeholders that are automatically replaced:
- `$WORKSPACE_NAME` - The workspace name
- `$WORKSPACE_ID` - Unique workspace identifier
- `$AGENT_NAME` - The agent's name
- `$AGENT_ID` - Unique agent identifier
- `$CLI_TYPE` - CLI type (claude-code, gemini, codex)
- `$CLI_FLAG` - CLI flag (--claude-code, --gemini, --codex)
- `$ROLE` - Agent role (Orchestrator or Specialist)
- `$TASK_DESCRIPTION` - Task description for the agent
- `$ADDITIONAL_CONTEXT` - Additional context if provided

**Example Customization:**
```markdown
# In ~/.pylon/prompts/orchestrator.md
# Add custom instructions at the beginning

## CUSTOM RULES FOR MY TEAM
- Always create a testing agent for every feature
- Use specific naming convention: feature-dev, feature-test
- Report progress every 30 minutes

# Rest of the template continues...
```

Your customizations are preserved across Pylon updates. Use `pylon reset-system-prompt` to restore defaults if needed.

## Features

### Core Orchestration
- **Multi-Agent System**: Sophisticated orchestrator-specialist architecture with automatic coordination
- **Spec-Driven Development**: Built-in spec-agent for requirements, design, and task planning
- **Smart Delegation**: Orchestrator NEVER implements - always delegates to specialist agents
- **Human-Readable Aliases**: Agents get meaningful names like 'backend-dev', 'frontend-dev', not 'specialist-1-2'
- **Unified Communication**: Clean message format with From/To addressing using aliases

### Development Modes
- **Spec Mode (Default)**: Full requirements → design → implementation workflow with spec-agent
- **Vibe Mode**: Quick prototyping without formal specs, direct implementation
- **Shortcut Command**: `pylon` equals `pylon create` for faster workspace creation

### Technical Features
- **Auto-sync**: Database automatically syncs with iTerm2 state before each command
- **Flexible creation**: Create workspaces with multiple agents (default: 1)
- **Dynamic expansion**: Add agents to existing workspaces on demand
- **Smart tracking**: Tracks workspace and agent status automatically
- **Custom aliases**: Use meaningful names for workspaces and agents
- **Batch operations**: Close multiple workspaces/agents in a single command
- **JSON automation**: Execute complex operations from JSON configuration files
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

### Prerequisites

1. **macOS with iTerm2 installed**
   - Download iTerm2 from [https://iterm2.com/](https://iterm2.com/)
   - Or install via Homebrew: `brew install --cask iterm2`
   - Minimum version: iTerm2 3.3.0 or later

2. **Enable iTerm2 Python API**
   - Open iTerm2
   - Go to **iTerm2 → Preferences** (or press `⌘,`)
   - Navigate to **General** tab
   - Click on **Magic** section
   - Check the box for **"Enable Python API"**
   - Restart iTerm2 for changes to take effect
   
   Note: The Python API allows Pylon to programmatically control iTerm2 windows, tabs, and panes.

3. **Python 3.8 or later**
   - Check your Python version: `python3 --version`
   - If needed, install via Homebrew: `brew install python@3.11`

## Important: Orchestrator Behavior

The orchestrator (position 0) in every workspace follows strict delegation rules:
- **NEVER writes code** - Always creates developer agents
- **NEVER implements features** - Delegates all implementation work
- **NEVER debugs directly** - Spawns debugging specialists
- **ALWAYS delegates** - Every task goes to specialist agents
- **ONLY orchestrates** - Planning, coordinating, and managing

This ensures proper multi-agent collaboration and prevents the orchestrator from becoming a bottleneck.

## Documentation

### Core Concepts
- [Agentic Loop Architecture](AGENTIC_LOOP.md) - Detailed explanation of the multi-agent system's architecture and workflow
- [Orchestrator Leadership](ORCHESTRATOR_LEADERSHIP.md) - Guide to the orchestrator's role and responsibilities

### Memory and Project Management
- [Memory and Project Management System](docs/MEMORY_AND_PROJECT_MANAGEMENT.md) - Comprehensive guide to Pylon's two-layer memory system
- [Quick Reference Guide](docs/QUICK_REFERENCE.md) - Essential commands and workflows for orchestrators and specialists

### Key Features
- **Spec-Driven Development** - Spec-agent creates requirements, design, and task documents in `.kiro/specs/`
- **Team Roster System** - Automatic tracking of agents and their responsibilities in `.pylon/TEAM_ROSTER.md`
- **Task Board System** - Dynamic task management similar to TAPD/Linear in `.pylon/tasks/`
- **Two-Layer Memory** - Pylon files for operational tracking + CLAUDE.md for shared long-term memory
- **Dependency Management** - Sequential agent spawning based on task dependencies
- **Smart Agent Aliases** - Meaningful role-based names instead of generic numbers

## Development

This project is designed to be modular and extensible. New commands can be added to the `pylon/commands` directory.