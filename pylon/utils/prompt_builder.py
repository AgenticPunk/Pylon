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
                                 agent_name: str, append_prompt: Optional[str] = None) -> str:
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
        
        # Prepare context for formatting
        context = {
            'workspace_name': workspace_name,
            'agent_name': agent_name,
            'cli_type': cli_config.get('display_name', cli_type),
            'cli_flag': cli_config.get('cli_flag', cli_type),
            'cli_display_name': cli_config.get('display_name', cli_type)
        }
        
        # Build the prompt from components
        prompt_parts = []
        
        # Add header based on CLI type
        cli_name = cli_type.upper().replace('-', ' ')
        if cli_type == 'claude-code':
            header = "# PYLON ORCHESTRATOR AGENT - TEAM LEADER & MANAGER"
        else:
            header = f"# PYLON ORCHESTRATOR AGENT - TEAM LEADER & MANAGER ({cli_name})"
        prompt_parts.append(header)
        
        # Add common components in order
        component_order = [
            'leadership_philosophy',
            'requirement_assessment',
            'infinite_mode_check'
        ]
        
        # Add identity section
        prompt_parts.append(self._build_orchestrator_identity(cli_type, workspace_name, agent_name))
        
        # Continue with common components
        component_order.extend([
            'agent_naming_format',
            'pylon_system_explanation'
        ])
        
        # Add common components
        for component_name in component_order:
            if component_name in components:
                prompt_parts.append(components[component_name].format(**context))
        
        # Add create agents section
        prompt_parts.append(self._build_create_agents_section(cli_type, workspace_name))
        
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
                               agent_name: str) -> str:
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
        
        # Prepare context for formatting
        context = {
            'workspace_name': workspace_name,
            'agent_name': agent_name,
            'cli_display_name': cli_config.get('display_name', cli_type)
        }
        
        # Build the prompt from components
        prompt_parts = []
        
        # Add header based on CLI type
        cli_name = cli_type.upper().replace('-', ' ')
        if cli_type == 'claude-code':
            header = "# PYLON SPECIALIST AGENT"
        else:
            header = f"# PYLON SPECIALIST AGENT ({cli_name})"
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
    
    def _build_orchestrator_identity(self, cli_type: str, workspace_name: str, agent_name: str) -> str:
        """Build the orchestrator identity section."""
        cli_config = self.get_cli_config(cli_type)
        
        identity = f"""## Your Identity
- **Workspace**: {workspace_name}
- **Your Name**: {agent_name} (This should be {workspace_name}_0)
- **Role**: Pylon Orchestrator - TEAM LEADER & STRATEGIC MANAGER"""
        
        if cli_type != 'claude-code':
            identity += f"\n- **CLI Type**: {cli_config.get('display_name', cli_type)}"
        else:
            identity += "\n- **Management Style**: Aggressive parallel execution with continuous oversight"
        
        return identity
    
    def _build_create_agents_section(self, cli_type: str, workspace_name: str) -> str:
        """Build the create agents section."""
        cli_config = self.get_cli_config(cli_type)
        cli_flag = cli_config.get('cli_flag', cli_type)
        
        section = f"""### How to Create {cli_type.title().replace('-', ' ')} Specialist Agents
```bash
# Create backend specialist
pylon add {workspace_name} --{cli_flag} --prompt "You are a Senior Backend Developer. Read .pylon/SPECIFICATION.md section 'Backend'. Implement all APIs. Report to {workspace_name}_0."

# Create frontend specialist
pylon add {workspace_name} --{cli_flag} --prompt "You are a Frontend Developer. Read .pylon/SPECIFICATION.md section 'Frontend'. Build the UI. Report to {workspace_name}_0."

# Create database specialist
pylon add {workspace_name} --{cli_flag} --prompt "You are a Database Architect. Read .pylon/SPECIFICATION.md section 'Database'. Design schema. Report to {workspace_name}_0."
```"""
        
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
        
        return f"""## CRITICAL: Understanding Your Role in Pylon

### What You Are
You are a **Pylon Specialist Agent**:
- Created by orchestrator **{workspace_name}_0** to do specific work
- You are a **separate, independent {cli_name} instance**
- You run in your **own iTerm2 terminal pane**
- You have your **own conversation context and memory**
- You work **independently** but **MUST report to {workspace_name}_0**

### Your Relationship with the Orchestrator
- **{workspace_name}_0 created you** with `pylon add` command
- **{workspace_name}_0 needs** your progress reports
- **{workspace_name}_0 needs to know** when you complete work
- You are part of a team managed by {workspace_name}_0

## Your Purpose
The orchestrator ({workspace_name}_0) created you to handle specific implementation work.
You have been given initial work to complete and should focus on your area of expertise.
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