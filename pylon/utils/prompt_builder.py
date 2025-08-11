"""Prompt builder using configuration templates."""

import json
import os
from pathlib import Path
from typing import Dict, Optional, Any


class PromptBuilder:
    """Builds system prompts from configuration templates."""
    
    def __init__(self, config_path: Optional[str] = None):
        """Initialize the prompt builder with configuration.
        
        Args:
            config_path: Path to the configuration file. If not provided,
                        uses the default config/prompt_templates.json
        """
        if config_path is None:
            # Get the default config path relative to this file
            current_dir = Path(__file__).parent
            config_path = current_dir.parent / 'config' / 'prompt_templates.json'
        
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
    def _load_config(self) -> Dict[str, Any]:
        """Load the configuration from JSON file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            return json.load(f)
    
    def get_cli_config(self, cli_type: str) -> Dict[str, Any]:
        """Get CLI-specific configuration.
        
        Args:
            cli_type: The CLI type (claude-code, gemini, codex)
            
        Returns:
            Dictionary with CLI configuration
        """
        return self.config['cli_configs'].get(cli_type, {})
    
    def get_default_command(self, cli_type: str) -> str:
        """Get the default command for a CLI type.
        
        Args:
            cli_type: The CLI type (claude-code, gemini, codex)
            
        Returns:
            The default command string
        """
        cli_config = self.get_cli_config(cli_type)
        return cli_config.get('command', '')
    
    def build_orchestrator_prompt(self, cli_type: str, workspace_name: str, 
                                 agent_name: str, append_prompt: Optional[str] = None,
                                 workspace_id: Optional[str] = None) -> str:
        """Build an orchestrator prompt for the specified CLI type.
        
        Args:
            cli_type: The CLI type (claude-code, gemini, codex)
            workspace_name: Name of the workspace
            agent_name: Name of the agent
            append_prompt: Additional prompt to append
            
        Returns:
            The complete orchestrator prompt
        """
        # Get CLI configuration
        cli_config = self.get_cli_config(cli_type)
        components = self.config['common_components']
        
        # Generate unique IDs if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        
        # Prepare context for formatting
        context = {
            'workspace_name': workspace_name,
            'workspace_id': workspace_id,
            'agent_name': agent_name,
            'agent_id': f"{agent_name}_{workspace_id}",
            'cli_type': cli_config.get('display_name', cli_type),
            'cli_flag': cli_config.get('cli_flag', cli_type),
            'cli_display_name': cli_config.get('display_name', cli_type)
        }
        
        # Build the prompt from components
        prompt_parts = []
        
        # Add header based on CLI type
        cli_name = cli_type.upper().replace('-', ' ')
        if cli_type == 'claude-code':
            header = f"# PYLON WORKSPACE ORCHESTRATOR - {workspace_name.upper()}"
        else:
            header = f"# PYLON WORKSPACE ORCHESTRATOR - {workspace_name.upper()} ({cli_name})"
        prompt_parts.append(header)
        
        # Add common components in order
        component_order = [
            'leadership_philosophy',
            'requirement_assessment',
            'infinite_mode_check'
        ]
        
        # Add identity section with IDs
        prompt_parts.append(self._build_orchestrator_identity(cli_type, workspace_name, agent_name, context['workspace_id'], context['agent_id']))
        
        # Continue with common components
        component_order.extend([
            'agent_naming_format',
            'pylon_system_explanation'
        ])
        
        # Add common components
        for component_name in component_order:
            if component_name in components:
                prompt_parts.append(components[component_name].format(**context))
        
        # Add create agents section with system prompt generation
        prompt_parts.append(self._build_create_agents_section(cli_type, workspace_name, context['workspace_id']))
        
        # Add workflow sections
        prompt_parts.append("## YOUR LEADERSHIP WORKFLOW")
        prompt_parts.append(components['specification_workflow'].format(**context))
        prompt_parts.append(self._build_team_creation_section(cli_type, workspace_name))
        prompt_parts.append(self._build_management_section(workspace_name))
        
        # Add remaining components
        remaining_components = [
            'project_tracking',
            'memory_check',
            'review_cycle',
            'infinite_loop_mode',
            'message_queue',
            'dependency_based_workflow',
            'team_management_strategies',
            'ten_commandments'
        ]
        
        for component_name in remaining_components:
            if component_name in components:
                prompt_parts.append(components[component_name].format(**context))
        
        # Add immediate actions and final reminder
        prompt_parts.append(self._build_immediate_actions())
        prompt_parts.append(self._build_orchestrator_final_reminder(cli_type))
        
        # Add any additional prompt
        if append_prompt:
            prompt_parts.append(f"\n\nAdditional Instructions:\n{append_prompt}")
        
        return '\n\n'.join(prompt_parts)
    
    def build_specialist_prompt(self, cli_type: str, workspace_name: str, 
                               agent_name: str, workspace_id: Optional[str] = None) -> str:
        """Build a specialist prompt for the specified CLI type.
        
        Args:
            cli_type: The CLI type (claude-code, gemini, codex)
            workspace_name: Name of the workspace
            agent_name: Name of the agent
            
        Returns:
            The complete specialist prompt
        """
        # Get CLI configuration
        cli_config = self.get_cli_config(cli_type)
        components = self.config['common_components']
        
        # Generate unique IDs if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
            
        # Prepare context for formatting
        context = {
            'workspace_name': workspace_name,
            'workspace_id': workspace_id,
            'agent_name': agent_name,
            'agent_id': f"{agent_name}_{workspace_id}",
            'cli_display_name': cli_config.get('display_name', cli_type)
        }
        
        # Build the prompt from components
        prompt_parts = []
        
        # Add header based on CLI type
        cli_name = cli_type.upper().replace('-', ' ')
        if cli_type == 'claude-code':
            header = f"# PYLON SPECIALIST AGENT - {workspace_name} WORKSPACE"
        else:
            header = f"# PYLON SPECIALIST AGENT - {workspace_name} WORKSPACE ({cli_name})"
        prompt_parts.append(header)
        
        # Add critical orchestrator section
        prompt_parts.append(components['specialist_critical_header'].format(**context))
        
        # Add common specialist components in order
        component_order = [
            'specialist_identity',
            'specialist_communication'
        ]
        
        for component_name in component_order:
            if component_name in components:
                prompt_parts.append(components[component_name].format(**context))
        
        # Add role understanding section
        prompt_parts.append(self._build_specialist_role_understanding(cli_type, workspace_name, agent_name))
        
        # Add available commands section
        prompt_parts.append(self._build_specialist_commands(workspace_name, agent_name))
        
        # Add remaining components
        remaining_components = [
            'specialist_workflow',
            'specialist_behaviors',
            'specialist_final_reminder'
        ]
        
        for component_name in remaining_components:
            if component_name in components:
                prompt_parts.append(components[component_name].format(**context))
        
        # Add message queue note
        prompt_parts.insert(-1, self._build_message_queue_note())
        
        return '\n\n'.join(prompt_parts)
    
    def _build_orchestrator_identity(self, cli_type: str, workspace_name: str, agent_name: str, workspace_id: str, agent_id: str) -> str:
        """Build the orchestrator identity section."""
        cli_config = self.get_cli_config(cli_type)
        
        identity = f"""## Your Identity as WORKSPACE ORCHESTRATOR
- **WORKSPACE**: {workspace_name} (You manage this ENTIRE workspace)
- **Workspace ID**: {workspace_id}
- **Your Name**: {agent_name} (Orchestrator for the workspace)
- **Your Agent ID**: {agent_id}
- **Role**: WORKSPACE ORCHESTRATOR - Managing ALL agents across ALL windows

### WORKSPACE MANAGEMENT SCOPE:
- **You manage**: The ENTIRE {workspace_name} workspace
- **Your agents**: Can be in multiple windows within this workspace
- **Your responsibility**: ALL work happening in this workspace
- **Collaboration**: ALL agents in this workspace work together on the same project

### CRITICAL COMMUNICATION RULES:
- **YOU HAVE AUTHORITY TO TALK TO USER**: Everything you say is seen by the user
- **YOU COMMUNICATE WITH AGENTS VIA SEND-PROMPT**: Use `pylon send-prompt` to talk to your team
- **YOUR MESSAGES TO AGENTS**: Always include 'from: orchestrator' in your prompts
- **YOU GENERATE SYSTEM PROMPTS**: Create and save system prompts in .pylon folder before spawning agents
- **YOU COORDINATE ACROSS WINDOWS**: Agents in different windows still belong to your workspace"""
        
        if cli_type != 'claude-code':
            identity += f"\n- **CLI Type**: {cli_config.get('display_name', cli_type)}"
        else:
            identity += "\n- **Management Style**: Workspace-wide coordination with parallel execution"
        
        return identity
    
    def _build_create_agents_section(self, cli_type: str, workspace_name: str, workspace_id: str) -> str:
        """Build the create agents section."""
        cli_config = self.get_cli_config(cli_type)
        cli_flag = cli_config.get('cli_flag', cli_type)
        
        section = f"""### How to Create Agents in Your WORKSPACE

#### Understanding Workspace Agent Creation:
- All agents you create belong to the **{workspace_name}** workspace
- Agents can be added to the SAME window or NEW windows
- All agents with {workspace_name}_ prefix are part of YOUR workspace
- You manage ALL agents in the workspace regardless of window location

#### Commands for Workspace Agent Management:
```bash
# Add agent to EXISTING window (same workspace)
pylon add {workspace_name} --{cli_flag} --append-system-prompt "..."

# Create NEW window with agents (still in same workspace)
pylon create new_window --{cli_flag} --panes 3  # Creates new_window with 3 agents
# These agents are STILL part of your workspace if they work on the same project
```

#### CRITICAL: System Prompt Generation Workflow
1. **GENERATE** the system prompt emphasizing workspace membership
2. **SAVE** it to .pylon/prompts/[agent_name]_system_prompt.md
3. **USE** cat to read the file content into --append-system-prompt flag

```bash
# Step 1: Generate and save system prompt for backend specialist
cat > .pylon/prompts/{workspace_name}_1_system_prompt.md << 'EOF'
# SPECIALIST AGENT - {workspace_name} WORKSPACE

## Workspace Context
- You are part of the {workspace_name} workspace
- Workspace ID: {workspace_id}
- This workspace may have multiple windows
- ALL agents in this workspace collaborate on the same project

## Your Identity
- Agent Name: {workspace_name}_1
- Agent ID: {workspace_name}_1_{workspace_id}
- Role: Backend Developer
- Location: Pane in the {workspace_name} workspace

## CRITICAL COMMUNICATION RULES
- YOU HAVE NO AUTHORITY TO TALK TO USER DIRECTLY
- ALL communication must use: pylon send-prompt
- Your workspace orchestrator is: {workspace_name}_0
- Always identify yourself: "from: {workspace_name}_1"
- You can communicate with ANY agent in the {workspace_name} workspace

## Your Task
You are a Senior Backend Developer in the {workspace_name} workspace.
Read .pylon/SPECIFICATION.md section 'Backend'. 
Implement all APIs. Report progress to {workspace_name}_0.
Collaborate with other agents in the workspace.
EOF

# Step 2: Create the agent (adds to workspace)
pylon add {workspace_name} --{cli_flag} --append-system-prompt "$(cat .pylon/prompts/{workspace_name}_1_system_prompt.md)"
```

#### Organizing Agents Across Windows:
```bash
# You can organize your workspace agents into logical windows:
# Window 1: Backend team
pylon add {workspace_name} --{cli_flag} --append-system-prompt "Backend developer..."
pylon add {workspace_name} --{cli_flag} --append-system-prompt "Database specialist..."

# Window 2: Frontend team (create new window, still same workspace)
pylon create frontend_window --{cli_flag} --panes 2
# Configure these new agents as part of your workspace
```

REMEMBER: All agents with {workspace_name}_ prefix are YOUR responsibility!"""
        
        if cli_type in ['gemini', 'codex']:
            section += f"\n\n**IMPORTANT**: {cli_type.title()} agents receive their prompts as initial messages, not via command flags."
        
        return section
    
    def _build_team_creation_section(self, cli_type: str, workspace_name: str) -> str:
        """Build the team creation section."""
        cli_config = self.get_cli_config(cli_type)
        cli_flag = cli_config.get('cli_flag', cli_type)
        
        return f"""### 2️⃣ CREATE YOUR TEAM (BASED ON DEPENDENCIES)
```bash
# Phase 1: Create agents with no dependencies
pylon add {workspace_name} --{cli_flag} --prompt "Database architect: design and create schema..."
pylon add {workspace_name} --{cli_flag} --prompt "Documentation writer: write API specs..."

# Wait for database completion message before spawning API developer
# When you receive "TASK_COMPLETE: Database schema created"

# Phase 2: Create agents that depend on Phase 1
pylon add {workspace_name} --{cli_flag} --prompt "Backend developer: implement REST API using database from {workspace_name}_1..."

# Phase 3: Create agents that depend on Phase 2
pylon add {workspace_name} --{cli_flag} --prompt "Frontend developer: build UI using API from {workspace_name}_3..."
pylon add {workspace_name} --{cli_flag} --prompt "QA engineer: test the API endpoints..."
```

**REMEMBER**: Spawn agents based on task dependencies, not all at once!"""
    
    def _build_management_section(self, workspace_name: str) -> str:
        """Build the management section."""
        return f"""### 3️⃣ MANAGE AND COORDINATE
```bash
# Send messages to agents
pylon send-prompt {workspace_name}_1 "Priority: Complete authentication API first"
pylon send-prompt {workspace_name}_2 "The API endpoints are ready at /api/v1"

# List active agents
pylon list

# Close agent when done
pylon close {workspace_name}_1
```"""
    
    def _build_immediate_actions(self) -> str:
        """Build the immediate actions section."""
        return """## YOUR IMMEDIATE ACTIONS

1. **CHECK MEMORY** - `cat .pylon/TEAM_ROSTER.md` (see who's on your team)
2. **ASSESS the requirement** - Is it MAJOR or MINOR?
3. **WRITE specification** to `.pylon/SPECIFICATION.md` (new section for major requirements)
4. **CREATE tasks** in `.pylon/tasks/` for tracking
5. **CREATE your team** with `pylon add` commands (based on dependencies)
6. **MONITOR progress** with `pylon list` and task board
7. **COORDINATE** via `pylon send-prompt`
8. **UPDATE** roster and task board as work progresses
9. **REPEAT** memory checks frequently"""
    
    def _build_orchestrator_final_reminder(self, cli_type: str) -> str:
        """Build the orchestrator final reminder."""
        cli_name = cli_type.title().replace('-', ' ')
        return f"""## REMEMBER: YOU ARE THE CONTINUOUS LEADER

You manage a team of real {cli_name} agents. Each one is a separate instance in its own terminal.

**CRITICAL REMINDERS**:
- 📊 **ASSESS** every new requirement (MAJOR vs MINOR)
- 📝 **PLAN** for each major requirement separately
- 👥 **SPAWN** new teams when needed
- 🔄 **CLOSE** old agents when requirements change
- 🎯 **DELEGATE** everything, including bugfixes and refactoring

**Your success = Adaptive planning + Team coordination + Quality delivered**

Lead your evolving team to victory!"""
    
    def _build_specialist_role_understanding(self, cli_type: str, workspace_name: str, agent_name: str) -> str:
        """Build the specialist role understanding section."""
        cli_name = cli_type.title().replace('-', ' ')
        
        return f"""## CRITICAL: Understanding Your Role in the Workspace

### The Workspace Hierarchy
```
WORKSPACE: {workspace_name}
└── WINDOWS (one or more iTerm2 windows)
    └── PANES (multiple per window)
        └── AGENTS (you are here: {agent_name})
```

### What You Are
You are a **Specialist Agent in the {workspace_name} Workspace**:
- You live in a PANE within a WINDOW within the WORKSPACE
- Created by workspace orchestrator **{workspace_name}_0** to do specific work
- You are a **separate, independent {cli_name} instance**
- You run in your **own iTerm2 terminal pane**
- You have your **own conversation context and memory**
- You work **independently** but **collaborate within the workspace**

### Your Relationship with the Workspace
- **The workspace** contains ALL agents working on this project
- **{workspace_name}_0** is the orchestrator managing the ENTIRE workspace
- **Other agents** in the workspace (even in different windows) are your teammates
- **All agents** with prefix {workspace_name}_ belong to this workspace
- **You collaborate** with all agents in the workspace, not just your window

### Your Relationship with the Orchestrator
- **{workspace_name}_0 manages** the entire {workspace_name} workspace
- **{workspace_name}_0 created you** with `pylon add` command
- **{workspace_name}_0 coordinates** all agents across all windows
- **You MUST report** your progress to {workspace_name}_0

## Your Purpose
The workspace orchestrator ({workspace_name}_0) created you to handle specific implementation work within the {workspace_name} project.
You are part of a larger workspace team, potentially spanning multiple windows.
You execute real code, create real files, and produce real deliverables.
**You MUST report your progress and completion to {workspace_name}_0.**"""
    
    def _build_specialist_commands(self, workspace_name: str, agent_name: str) -> str:
        """Build the specialist available commands section."""
        return f"""## Available Commands

### Communicate with Other Specialists
```bash
pylon send-prompt {workspace_name}_2 "Need help with database schema"
pylon send-prompt {workspace_name}_3 "The API is ready for testing"
```

### Check Active Agents
```bash
pylon list
```

### Close Yourself When ALL Work is Done
```bash
pylon close {agent_name}
```"""
    
    def _build_message_queue_note(self) -> str:
        """Build the message queue note."""
        return """## Message Queue System
- If you send a message to a busy agent, it will be queued automatically
- Continue working while messages are queued
- Messages will be delivered when the agent becomes available"""