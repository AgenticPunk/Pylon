# Pylon JSON Configuration Examples

This directory contains various JSON configuration examples for the Pylon execute command, demonstrating different use cases and the new agent configuration format.

## Configuration Format

Pylon supports two configuration formats:
1. **Legacy Format** - Simple configuration for basic use cases
2. **Advanced Agent Format (v1.0)** - Full control over individual agent configurations

## Example Files

### Basic Examples
- `simple_claude_session.json` - Basic Claude session with default settings
- `gemini_session.json` - Basic Gemini session with auto-handled auth delay
- `create_session.json` - Legacy format example for creating sessions
- `team_workspace.json` - Legacy format for team collaboration

### Advanced Agent Configurations
- `agent_config_example.json` - Mixed agents with different tools (Claude, Aider)
- `simple_agent_test.json` - Simple example with system prompts

### Specialized Teams
- `specialized_agents.json` - Full-stack development team with role-specific prompts
- `code_review_team.json` - Security, performance, and architecture reviewers
- `testing_specialists.json` - Unit, integration, E2E, and performance testers
- `data_science_team.json` - Data engineering and ML team setup

### Language-Specific Configurations
- `language_specific_agents.json` - Polyglot microservices team (Python, Go, Rust, Java, Node.js, Kotlin)
- `mobile_development.json` - iOS, Android, and React Native specialists

### Mixed Tools
- `mixed_tools.json` - Combining different AI tools (Claude, Aider, Cursor)
- `mixed_ai_team.json` - Collaboration between Claude and Gemini agents

### Automation Examples
- `automated_workflow.json` - Development workflow with code generation, review, and testing
- `batch_analysis.json` - Data analysis pipeline with specialized agents
- `interactive_debug.json` - Debugging session with problem solver
- `prompt_automation.sh` - Shell script demonstrating automated prompt sending

### Workflow Examples
- `workflow_example.json` - Multi-step workflow with delays and coordination
- `gemini_workflow.json` - Gemini-specific workflow with proper auth delay handling
- `interrupt_workflow.json` - Demonstrates proper interrupt handling with delays
- `stop_all_demo.json` - Shows stopping all panes in a window

## Usage

Execute any configuration file:
```bash
pylon execute examples/specialized_agents.json
```

Or use inline JSON:
```bash
pylon execute '{
  "version": "1.0",
  "action": "create",
  "window_alias": "my_session",
  "panes": 2,
  "agents": [
    {
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "You are a helpful coding assistant."
        }
      }
    }
  ]
}'
```

## Workflow Automation

Pylon supports sophisticated workflow automation through JSON configuration:

### Sequential Workflow Execution
```json
{
  "workflow": [
    {"action": "create", "window_alias": "project", "panes": 2},
    {"delay": 2, "action": "send-prompt", "alias": "project_0", "prompt": "task 1"},
    {"delay": 3, "action": "send-prompt", "alias": "project_1", "prompt": "task 2"}
  ]
}
```

### Interrupting Running Commands
```bash
# Stop a running command
pylon stop session_alias

# To interrupt and send new prompt, use workflow:
{
  "workflow": [
    {"action": "stop", "alias": "session_alias"},
    {"delay": 1, "action": "send-prompt", "alias": "session_alias", "prompt": "new command"}
  ]
}
```

### Workflow Examples
- See `workflow_example.json` for a complete development workflow
- See `interrupt_workflow.json` for proper interrupt handling with delays
- See `stop_all_demo.json` for managing multiple panes

## Prompt Automation

The `--prompt` flag and `send-prompt` command enable powerful automation workflows:

### Creating Sessions with Initial Prompts
```bash
# Create and immediately send a prompt
pylon create analysis --claude-code --panes 2 --prompt "analyze the performance of our web application"

# Gemini sessions with automatic auth delay handling
pylon create --gemini --panes 2 --prompt "design a microservices architecture"

# Multi-line prompts
pylon create --claude-code --prompt "write a Python script that:\n1. Reads CSV files\n2. Processes data\n3. Generates reports"
```

### Note on Gemini Sessions
Gemini CLI requires ~6 seconds for authentication when starting. The `--prompt` flag automatically handles this delay. For manual `send-prompt` commands to existing Gemini sessions, no delay is needed.

### Sending Prompts to Existing Sessions
```bash
# Send to specific pane
pylon send-prompt code_generator "create a REST API endpoint for user management"

# Send to all panes in a window
pylon send-prompt debug_session "help me fix this error: ImportError: No module named 'requests'"

# Chain multiple prompts
pylon send-prompt analyzer "load the dataset from data.csv"
sleep 2
pylon send-prompt analyzer "show me the first 10 rows"
sleep 2
pylon send-prompt analyzer "create a histogram of the age distribution"
```

### Automation Scripts
See `prompt_automation.sh` for a complete example of automating a development workflow:
1. Create specialized agents
2. Send initial tasks to each agent
3. Coordinate multi-step workflows

## Key Features

### System Prompts
Configure specialized behavior for each agent:
```json
"flags": {
  "--system-prompt": "You are a React expert focusing on performance..."
}
```

### Multiple Tools
Mix different AI tools in the same session:
```json
"agents": [
  {"type": "claude", "config": {...}},
  {"type": "custom", "config": {"command": "aider", ...}}
]
```

### Environment Variables
Set custom environment variables per agent:
```json
"environment": {
  "ANTHROPIC_API_KEY": "$ANTHROPIC_API_KEY",
  "CUSTOM_VAR": "value"
}
```

### Layouts
Support for different pane layouts:
- `horizontal` - Side by side
- `vertical` - Stacked
- `grid` - Optimal for 4+ panes