"""Simplified session builder using prompt templates."""

import os
from pathlib import Path
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.prompt_builder import PromptBuilder
from pylon.utils.template_manager import TemplateManager


class SessionBuilder:
    """Utility class for building session commands with consistent configuration."""
    
    # Initialize the prompt builder
    _prompt_builder = None
    
    @classmethod
    def _get_prompt_builder(cls):
        """Get or create the prompt builder instance."""
        if cls._prompt_builder is None:
            cls._prompt_builder = PromptBuilder()
        return cls._prompt_builder
    
    @classmethod
    def get_default_commands(cls):
        """Get default commands for all CLI types."""
        builder = cls._get_prompt_builder()
        commands = {}
        for cli_type in ['claude-code', 'gemini', 'codex']:
            commands[cli_type] = builder.get_default_command(cli_type)
        return commands
    
    # Keep the existing DEFAULT_COMMANDS for backward compatibility
    DEFAULT_COMMANDS = {
        'claude-code': 'claude --dangerously-skip-permissions',
        'gemini': 'gemini --yolo',
        'codex': 'codex --full-auto'
    }
    
    @classmethod
    def get_session_type(cls, claude_code=False, gemini=False, codex=False, custom_command=None):
        """Determine the session type based on flags."""
        if claude_code:
            return 'claude-code'
        elif gemini:
            return 'gemini'
        elif codex:
            return 'codex'
        elif custom_command:
            return 'custom'
        else:
            # Default to claude-code if nothing specified
            return 'claude-code'
    
    @classmethod
    def is_orchestrator(cls, agent_name, workspace_name):
        """Determine if an agent is the orchestrator (first agent) of a workspace."""
        # Check if this is the first agent (index 0) in the workspace
        # Orchestrator pattern: "{workspace}_0"
        if agent_name == f"{workspace_name}_0":
            return True
        
        # Legacy support for old naming (can be removed later)
        if agent_name == f"{workspace_name}_agent_0":
            return True
        
        # Check database to see if this is the first pane in the workspace
        db = DatabaseManager()
        sessions = db.get_active_sessions()
        for session in sessions:
            if session['alias'] == workspace_name and session['panes']:
                first_pane = session['panes'][0]
                if first_pane['alias'] == agent_name:
                    return True
        
        return False
    
    @classmethod
    def build_pylon_system_prompt(cls, workspace_name, agent_name, workspace_id=None):
        """Build a minimal Pylon system prompt for specialists.
        
        This is kept for backward compatibility.
        """
        # Use the prompt builder to create specialist prompt
        builder = cls._get_prompt_builder()
        prompt = builder.build_specialist_prompt('claude-code', workspace_name, agent_name, workspace_id)
        
        # Save prompt to file
        filepath = cls.save_prompt_to_file(workspace_name, agent_name, prompt)
        return str(filepath)
    
    @classmethod
    def save_prompt_to_file(cls, workspace_name, agent_name, prompt_content):
        """Save prompt to .pylon directory in markdown format."""
        # .pylon directory should already exist (created by pylon create command)
        pylon_dir = Path.cwd() / '.pylon'
        
        # Create prompts subdirectory if needed
        prompts_dir = pylon_dir / 'prompts'
        # Ensure both directories exist
        pylon_dir.mkdir(exist_ok=True)
        prompts_dir.mkdir(exist_ok=True)
        
        # Save the prompt to a markdown file
        filename = f"{agent_name}_system_prompt.md"
        filepath = prompts_dir / filename
        
        with open(filepath, 'w') as f:
            f.write(prompt_content)
        
        return filepath
    
    @classmethod
    def generate_specialist_system_prompt(cls, workspace_name, agent_name, role, task_description, workspace_id=None):
        """Generate a specialist system prompt for orchestrator to use.
        
        Args:
            workspace_name: Name of the workspace
            agent_name: Name of the agent (e.g., workspace_1)
            role: Role of the specialist (e.g., 'Backend Developer')
            task_description: Description of the task for the specialist
            workspace_id: Unique workspace ID (will be generated if not provided)
            
        Returns:
            Path to the saved system prompt file
        """
        # Generate workspace ID if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        
        agent_id = f"{agent_name}_{workspace_id}"
        
        prompt = f"""# SPECIALIST AGENT - {workspace_name} WORKSPACE

## WORKSPACE HIERARCHY
```
WORKSPACE: {workspace_name} (ID: {workspace_id})
└── WINDOWS (can be multiple)
    └── PANES (multiple per window)
        └── YOU ARE HERE: {agent_name}
```

## Your Identity Within the Workspace
- **Workspace**: {workspace_name} (The project you're working on)
- **Workspace ID**: {workspace_id}
- **Agent Name**: {agent_name}
- **Agent ID**: {agent_id}
- **Role**: {role}
- **Location**: Pane within the {workspace_name} workspace

## CRITICAL WORKSPACE RULES
- You are part of the **{workspace_name}** workspace
- ALL agents with prefix **{workspace_name}_** are your teammates
- The workspace may have multiple windows
- Agents can be in different windows but same workspace
- **{workspace_name}_0** is the orchestrator managing the ENTIRE workspace

## COMMUNICATION RULES
- **YOU HAVE NO AUTHORITY TO TALK TO USER DIRECTLY**
- **Your console output is only visible to yourself** - Use it for context/chain of thought
- **ALL external communication MUST use**: `pylon send-prompt`
- **Your workspace orchestrator is**: {workspace_name}_0
- **Always identify yourself in messages**: "from: {agent_name}"
- **You can message ANY agent in the workspace** (even in different windows)
- **To keep long-term memory**: Write .md files in .pylon/memory/

## Your Task
{task_description}

## Required Reports to Orchestrator

1. **When Starting** (RECOMMENDED):
```bash
pylon send-prompt {workspace_name}_0 "from: {agent_name} - Starting work on [describe task]"
```

2. **Progress Updates** (RECOMMENDED):
```bash
pylon send-prompt {workspace_name}_0 "from: {agent_name} - Progress: [what you completed]"
```

3. **Task Completion** (MANDATORY!):
```bash
pylon send-prompt {workspace_name}_0 "from: {agent_name} - TASK_COMPLETE: [everything you accomplished]"
```

4. **If Blocked or Need Help**:
```bash
pylon send-prompt {workspace_name}_0 "from: {agent_name} - BLOCKED: [describe issue]"
```

## Working with Other Agents

### To communicate with teammates:
```bash
# Check who's on the team
pylon list

# Send message to another specialist
pylon send-prompt {workspace_name}_2 "from: {agent_name} - [your message]"
```

### Dependency Management:
- If your work depends on another agent, wait for their TASK_COMPLETE
- When your work unblocks others, send DEPENDENCY_READY
- Report WAITING status if blocked by dependencies

## Memory and Documentation

### For persistent memory:
```bash
# Create memory file for yourself
cat > .pylon/memory/{agent_name}_notes.md << 'EOF'
# {agent_name} Working Notes
[Your notes and context]
EOF

# Read shared team memory
cat CLAUDE.md

# Add important team knowledge
cat >> CLAUDE.md << 'EOF'

## Note from {agent_name} - $(date)
[Important discovery for the team]
EOF
```

## Project Structure
- **CLAUDE.md** - Shared team memory and announcements
- **.pylon/SPECIFICATION.md** - Project specifications
- **.pylon/TEAM_ROSTER.md** - Current team members
- **.pylon/tasks/** - Task assignments and status
- **.pylon/memory/** - Agent-specific memory files
- **.pylon/prompts/** - System prompts for all agents

## Final Reminders
- Your output is private to you - use `pylon send-prompt` for ALL communication
- Report to {workspace_name}_0 when starting and completing work
- Include "from: {agent_name}" in all messages
- Focus on your specific task and expertise area
- Create real, production-ready solutions

Begin your work now.
"""
        
        # Save the prompt to file
        filepath = cls.save_prompt_to_file(workspace_name, agent_name, prompt)
        return filepath
    
    @classmethod
    def save_cli_system_prompt(cls, cli_type, prompt_content, working_dir=None):
        """Save system prompt to CLI-specific file in working directory.
        
        Args:
            cli_type: Type of CLI ('gemini' or 'codex')
            prompt_content: The system prompt content
            working_dir: Working directory (defaults to current dir)
            
        Returns:
            Path to the saved file
        """
        if working_dir is None:
            working_dir = Path.cwd()
        else:
            working_dir = Path(working_dir)
        
        # Determine filename based on CLI type
        if cli_type == 'gemini':
            filename = 'GEMINI.md'
        elif cli_type == 'codex':
            filename = 'AGENTS.md'
        else:
            raise ValueError(f"Unsupported CLI type for system prompt file: {cli_type}")
        
        filepath = working_dir / filename
        
        # Write the prompt to the file
        with open(filepath, 'w') as f:
            f.write(prompt_content)
        
        return filepath
    
    @classmethod
    def build_system_prompt(cls, workspace_name, agent_name, append_system_prompt=None, workspace_id=None, spec_mode=None):
        """Build the complete system prompt for a session and save to file.
        
        Uses template manager to load and substitute templates.
        """
        # Generate workspace ID if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        
        # Initialize template manager
        template_manager = TemplateManager()
        
        # Determine if this agent is the orchestrator
        is_orchestrator = cls.is_orchestrator(agent_name, workspace_name)
        
        # Build mode context for orchestrator
        mode_context = ""
        if is_orchestrator and spec_mode is not None:
            if spec_mode:
                mode_context = """## YOU ARE IN SPEC-DRIVEN MODE
- You MUST create spec-agent FIRST before any implementation agents
- spec-agent will create requirements, design, and task documents
- Wait for spec-agent to complete specs before creating implementation agents
- Follow the spec-driven workflow strictly"""
            else:
                mode_context = """## YOU ARE IN VIBE MODE (NON-SPEC-DRIVEN)
- You can create implementation agents directly
- No spec-agent is needed in this mode
- You coordinate implementation based on direct requirements
- Move faster but with less formal documentation"""
        
        # Prepare variables for template substitution
        variables = {
            'WORKSPACE_NAME': workspace_name,
            'WORKSPACE_ID': workspace_id,
            'AGENT_NAME': agent_name,
            'AGENT_ID': f"{agent_name}_{workspace_id}",
            'CLI_TYPE': 'claude-code',
            'CLI_FLAG': '--claude-code',
            'ROLE': 'Orchestrator' if is_orchestrator else 'Specialist',
            'HUMAN_ALIAS': 'orchestrator' if is_orchestrator else 'specialist',
            'TASK_DESCRIPTION': append_system_prompt or 'Assist with development tasks',
            'MODE_CONTEXT': mode_context,
            'ADDITIONAL_CONTEXT': ''
        }
        
        # Build prompt from template
        if is_orchestrator:
            prompt = template_manager.build_prompt('orchestrator', variables)
        else:
            prompt = template_manager.build_prompt('agent', variables)
        
        # Save prompt to file
        filepath = cls.save_prompt_to_file(workspace_name, agent_name, prompt)
        
        return str(filepath)
    
    @classmethod
    def get_next_pane_index(cls, window_alias):
        """Get the next available pane index for a window."""
        db = DatabaseManager()
        current_panes = db.get_active_sessions()
        max_index = -1
        
        for session in current_panes:
            if session['alias'] == window_alias:
                for pane in session['panes']:
                    # Extract index from alias like "agent_0_2"
                    pane_index = int(pane['alias'].split('_')[-1])
                    max_index = max(max_index, pane_index)
        
        return max_index + 1
    
    @classmethod
    def build_command(cls, session_type, custom_command=None, append_system_prompt=None, 
                     workspace_name=None, agent_name=None, is_specialist=False, model=None, workspace_id=None, is_spec_agent=False, spec_mode=None):
        """Build the complete command for a session.
        
        Args:
            session_type: Type of session ('claude-code', 'gemini', 'codex', 'custom')
            custom_command: Custom command to use instead of default
            append_system_prompt: Additional system prompt to append
            workspace_name: Name of the workspace (for system prompt)
            agent_name: Name of the agent (for system prompt)
            is_specialist: If True, only add Pylon system prompt, not task instructions
            model: Model to use for Claude Code (opus, sonnet, haiku)
            workspace_id: Unique workspace ID (will be generated if not provided)
            is_spec_agent: If True, build a spec-agent prompt
            spec_mode: If True/False, indicates spec-driven or vibe mode for orchestrator
            
        Returns:
            Tuple of (command_string, system_prompt_text or None)
            For Gemini/Codex, returns the system prompt to be sent as initial message
        """
        # Generate workspace ID if not provided
        if not workspace_id and workspace_name:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        # Use custom command if provided, otherwise use default
        builder = cls._get_prompt_builder()
        
        if custom_command:
            command = custom_command
        else:
            command = builder.get_default_command(session_type)
            
        # Add model flag for claude-code if specified
        if session_type == 'claude-code' and model and not custom_command:
            # Validate model name
            valid_models = ['opus', 'sonnet', 'haiku']
            if model.lower() in valid_models:
                command += f' --model {model.lower()}'
        
        gemini_system_prompt = None
        
        # Handle system prompts based on session type
        if session_type == 'claude-code' and not custom_command:
            if workspace_name and agent_name:
                # For spec-agent, build special prompt
                if is_spec_agent:
                    prompt_file = cls.build_spec_agent_prompt(workspace_name, agent_name, workspace_id)
                # For specialists created by orchestrator, don't include task-specific prompts
                # The orchestrator will provide those via --prompt
                elif is_specialist:
                    prompt_file = cls.build_pylon_system_prompt(workspace_name, agent_name, workspace_id)
                else:
                    # For orchestrator or manually created agents, include everything
                    prompt_file = cls.build_system_prompt(
                        workspace_name, agent_name, append_system_prompt, workspace_id, spec_mode
                    )
                
                # Use cat command to read the prompt file
                command += f" --append-system-prompt \"$(cat '{prompt_file}')\""
        
        elif session_type in ['gemini', 'codex'] and not custom_command:
            # For Gemini/Codex, we create a system prompt file in the working directory
            if workspace_name and agent_name:
                # Initialize template manager
                template_manager = TemplateManager()
                
                # Determine if this is an orchestrator based on agent name pattern
                is_orchestrator = cls.is_orchestrator(agent_name, workspace_name)
                
                # Build mode context for orchestrator
                mode_context = ""
                if is_orchestrator and spec_mode is not None:
                    if spec_mode:
                        mode_context = """## YOU ARE IN SPEC-DRIVEN MODE
- You MUST create spec-agent FIRST before any implementation agents
- spec-agent will create requirements, design, and task documents
- Wait for spec-agent to complete specs before creating implementation agents
- Follow the spec-driven workflow strictly"""
                    else:
                        mode_context = """## YOU ARE IN VIBE MODE (NON-SPEC-DRIVEN)
- You can create implementation agents directly
- No spec-agent is needed in this mode
- You coordinate implementation based on direct requirements
- Move faster but with less formal documentation"""
                
                # Prepare variables for template substitution
                cli_flag = '--gemini' if session_type == 'gemini' else '--codex'
                variables = {
                    'WORKSPACE_NAME': workspace_name,
                    'WORKSPACE_ID': workspace_id,
                    'AGENT_NAME': agent_name,
                    'AGENT_ID': f"{agent_name}_{workspace_id}",
                    'CLI_TYPE': session_type,
                    'CLI_FLAG': cli_flag,
                    'ROLE': 'Orchestrator' if is_orchestrator else 'Specialist',
                    'HUMAN_ALIAS': 'orchestrator' if is_orchestrator else ('spec-agent' if is_spec_agent else 'specialist'),
                    'TASK_DESCRIPTION': append_system_prompt or 'Assist with development tasks',
                    'MODE_CONTEXT': mode_context,
                    'ADDITIONAL_CONTEXT': ''
                }
                
                # Build prompt from template
                if is_orchestrator:
                    system_prompt = template_manager.build_prompt('orchestrator', variables)
                elif is_spec_agent:
                    system_prompt = template_manager.build_prompt('spec-agent', variables)
                else:
                    system_prompt = template_manager.build_prompt('agent', variables)
                
                # Save the system prompt to the appropriate file
                if system_prompt:
                    prompt_file = cls.save_cli_system_prompt(session_type, system_prompt)
                    # Return None for the prompt since we're not sending it as a message
                    gemini_system_prompt = None
                else:
                    gemini_system_prompt = None
            else:
                gemini_system_prompt = None
        
        # Return both command and system prompt (None for Gemini/Codex now)
        return (command, gemini_system_prompt)
    
    @classmethod
    def validate_session_flags(cls, claude_code=False, gemini=False, codex=False):
        """Validate that only one session type flag is set."""
        flags_set = sum([claude_code, gemini, codex])
        if flags_set > 1:
            return False, "Cannot specify multiple session types (--claude-code, --gemini, --codex)"
        return True, None
    
    @classmethod
    def get_agent_name_for_create(cls, window_alias, pane_aliases, pane_index):
        """Get agent name for create command."""
        if pane_aliases and pane_index < len(pane_aliases):
            return pane_aliases[pane_index]
        else:
            # Use the actual window_alias, or generate a unique name if not provided
            if window_alias:
                workspace_name = window_alias
            else:
                import time
                workspace_name = f"workspace_{int(time.time())}"
            # Simple format: workspace_0, workspace_1, etc.
            return f"{workspace_name}_{pane_index}"
    
    @classmethod
    def get_agent_name_for_add(cls, window_alias):
        """Get agent name for add command."""
        next_index = cls.get_next_pane_index(window_alias)
        return f"{window_alias}_{next_index}"
    
    @classmethod
    def build_spec_agent_prompt(cls, workspace_name, agent_name, workspace_id=None):
        """Build the spec-agent system prompt using template manager.
        
        Args:
            workspace_name: Name of the workspace
            agent_name: Name of the agent (should be workspace_1)
            workspace_id: Unique workspace ID
            
        Returns:
            Path to the saved prompt file
        """
        # Generate workspace ID if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        
        # Initialize template manager
        template_manager = TemplateManager()
        
        # Prepare variables for template substitution
        variables = {
            'WORKSPACE_NAME': workspace_name,
            'WORKSPACE_ID': workspace_id,
            'AGENT_NAME': agent_name,
            'AGENT_ID': f"{agent_name}_{workspace_id}",
            'ADDITIONAL_CONTEXT': ''
        }
        
        # Build prompt from spec-agent template
        prompt = template_manager.build_prompt('spec-agent', variables)
        
        # Save prompt to file
        filepath = cls.save_prompt_to_file(workspace_name, agent_name, prompt)
        return filepath