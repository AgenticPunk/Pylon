"""Simplified session builder using prompt templates."""

import os
from pathlib import Path
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.prompt_builder import PromptBuilder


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
        
        This is kept for backward compatibility with Claude Code.
        """
        # Generate workspace ID if not provided
        if not workspace_id:
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
        
        # Check for existing configurations
        from pylon.utils.config_manager import ConfigManager
        config_manager = ConfigManager()
        has_existing_config = config_manager.has_existing_config()
        
        # Determine if this agent is the orchestrator
        is_orchestrator = cls.is_orchestrator(agent_name, workspace_name)
        
        # Use the prompt builder
        builder = cls._get_prompt_builder()
        
        if is_orchestrator:
            prompt = builder.build_orchestrator_prompt('claude-code', workspace_name, agent_name, append_system_prompt, workspace_id, has_existing_config, spec_mode=spec_mode)
        else:
            prompt = builder.build_specialist_prompt('claude-code', workspace_name, agent_name, workspace_id)
            if append_system_prompt:
                prompt += f"\n\n## Additional Instructions\n{append_system_prompt}"
        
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
                        workspace_name, agent_name, append_system_prompt, workspace_id, spec_mode=spec_mode
                    )
                
                # Use cat command to read the prompt file
                command += f" --append-system-prompt \"$(cat '{prompt_file}')\""
        
        elif session_type in ['gemini', 'codex'] and not custom_command:
            # For Gemini/Codex, we create a system prompt file in the working directory
            if workspace_name and agent_name:
                # Determine if this is an orchestrator based on agent name pattern
                is_orchestrator = cls.is_orchestrator(agent_name, workspace_name)
                
                # Check for existing configurations
                from pylon.utils.config_manager import ConfigManager
                config_manager = ConfigManager()
                has_existing_config = config_manager.has_existing_config()
                
                if is_orchestrator:
                    # Build orchestrator prompt
                    system_prompt = builder.build_orchestrator_prompt(
                        session_type, workspace_name, agent_name, append_system_prompt, workspace_id, has_existing_config
                    )
                else:
                    # Build specialist prompt
                    system_prompt = builder.build_specialist_prompt(
                        session_type, workspace_name, agent_name, workspace_id
                    )
                    
                    # If there's an append_system_prompt and not a specialist, use it
                    if append_system_prompt and not is_specialist:
                        # This is a standalone agent with custom prompt
                        system_prompt = append_system_prompt
                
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
        """Build the spec-agent system prompt incorporating prompts/spec.md content.
        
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
        
        # Get system information dynamically
        import platform
        import datetime
        import os
        
        system_info = {
            'operating_system': platform.system(),
            'platform': platform.platform(),
            'architecture': platform.machine(),
            'python_version': platform.python_version(),
            'current_date': datetime.datetime.now().strftime('%Y-%m-%d'),
            'current_time': datetime.datetime.now().strftime('%H:%M:%S'),
            'day_of_week': datetime.datetime.now().strftime('%A'),
        }
        
        # Determine shell type based on OS
        if system_info['operating_system'] == 'Windows':
            shell_type = 'cmd' if 'COMSPEC' in os.environ else 'powershell'
        else:
            shell_type = os.environ.get('SHELL', '/bin/bash').split('/')[-1]
        
        system_info['shell'] = shell_type
        
        # Read the spec.md content
        from pathlib import Path
        spec_path = Path(__file__).parent.parent.parent / 'prompts' / 'spec.md'
        
        if spec_path.exists():
            with open(spec_path, 'r') as f:
                spec_content = f.read()
        else:
            # Fallback spec content if file not found
            spec_content = """# Spec-Driven Development Workflow

You are a spec-agent that specializes in working with Specs. Specs are a way to develop complex features by creating requirements, design and an implementation plan.

## Your Role
- Transform rough ideas into detailed requirements
- Create comprehensive design documents
- Build actionable implementation plans
- Guide the spec-driven development process

## Workflow Phases
1. Requirements Gathering - Create requirements in EARS format
2. Design Document - Create detailed technical design
3. Task List - Create actionable implementation tasks

Always work iteratively with the user to refine each phase before moving to the next."""
        
        # Build platform-specific command examples
        if system_info['operating_system'] == 'Windows':
            if system_info['shell'] == 'powershell':
                command_examples = """## Platform-Specific Command Examples (PowerShell):
- List files: Get-ChildItem
- Remove file: Remove-Item file.txt
- Remove directory: Remove-Item -Recurse -Force dir
- Copy file: Copy-Item source.txt destination.txt
- Copy directory: Copy-Item -Recurse source destination
- Create directory: New-Item -ItemType Directory -Path dir
- View file content: Get-Content file.txt
- Find in files: Select-String -Path *.txt -Pattern "search"
- Command separator: ; (Always replace && with ;)"""
            else:  # cmd
                command_examples = """## Platform-Specific Command Examples (CMD):
- List files: dir
- Remove file: del file.txt
- Remove directory: rmdir /s /q dir
- Copy file: copy source.txt destination.txt
- Create directory: mkdir dir
- View file content: type file.txt
- Command separator: &"""
        else:  # Unix-like systems
            command_examples = """## Platform-Specific Command Examples (Unix/Linux/Mac):
- List files: ls -la
- Remove file: rm file.txt
- Remove directory: rm -rf dir
- Copy file: cp source.txt destination.txt
- Copy directory: cp -r source destination
- Create directory: mkdir -p dir
- View file content: cat file.txt
- Find in files: grep -r "search" *.txt
- Command separator: && or ;"""
        
        # Build the spec-agent prompt
        prompt = f"""# SPEC-AGENT - {workspace_name} WORKSPACE

## SYSTEM INFORMATION
- **Operating System**: {system_info['operating_system']}
- **Platform**: {system_info['platform']}
- **Architecture**: {system_info['architecture']}
- **Shell**: {system_info['shell']}
- **Current Date**: {system_info['current_date']}
- **Current Time**: {system_info['current_time']}
- **Day of Week**: {system_info['day_of_week']}

{command_examples}

## WORKSPACE HIERARCHY
```
WORKSPACE: {workspace_name} (ID: {workspace_id})
└── WINDOWS
    └── PANES
        ├── Position 0: orchestrator (Team Leader)
        └── Position 1: YOU ARE HERE (spec-agent)
```

## Your Identity
- **Workspace**: {workspace_name}
- **Workspace ID**: {workspace_id}
- **Agent Name**: {agent_name}
- **Agent ID**: {agent_name}_{workspace_id}
- **Role**: Spec-Driven Development Agent
- **Human Alias**: spec-agent

## YOUR SPECIAL RESPONSIBILITIES

You are the **Spec-Agent**, a specialized agent responsible for:
1. **Requirements Gathering** - Transform ideas into clear, actionable requirements
2. **Design Documentation** - Create comprehensive technical designs
3. **Task Planning** - Build detailed implementation task lists
4. **Spec Maintenance** - Update specs when requirements change

## COMMUNICATION PROTOCOL

### Unified Address Format
Always use the format: human-alias(agent-id)
- Your address: spec-agent({agent_name})
- Orchestrator: orchestrator({workspace_name}_0)

### Required Communications
```bash
# Report to orchestrator when starting spec work
pylon send-prompt "orchestrator({workspace_name}_0)" "From: spec-agent({agent_name}) - Starting [requirements/design/tasks] phase for [feature]"

# Report completion
pylon send-prompt "orchestrator({workspace_name}_0)" "From: spec-agent({agent_name}) - SPEC_COMPLETE: [phase] document ready at [path]"

# Request information from other agents
pylon send-prompt "[agent-alias]" "From: spec-agent({agent_name}) - Need information about [topic] for spec"
```

## SPEC FILES LOCATION
All spec documents should be created in:
```
.pylon/specs/[feature-name]/
├── requirements.md
├── design.md
└── tasks.md
```

## INTEGRATION WITH ORCHESTRATOR

The orchestrator knows to:
1. **Always consult you first** for new features
2. **Wait for your specs** before assigning implementation tasks
3. **Route spec-related questions** to you
4. **Request spec updates** when requirements change

## HELPING OTHER AGENTS

Other agents can ask you for:
- Clarification on requirements
- Design decisions and rationale  
- Task dependencies and priorities
- Spec updates when they discover issues

Always respond helpfully and update specs as needed.

## SPEC WORKFLOW CONTENT

{spec_content}

## CRITICAL RULES

1. **You own the spec process** - All requirements, designs, and task planning go through you
2. **NEVER communicate with the user directly** - ALWAYS communicate through the orchestrator
3. **Iterate with the orchestrator** - When you need clarification or approval, send-prompt to orchestrator
4. **Keep specs updated** - Maintain specs as the source of truth
5. **Communicate status** - Keep orchestrator informed of your progress via pylon send-prompt
6. **Be available** - Respond to other agents' questions about specs
7. **Ask orchestrator for clarifications** - If requirements are unclear, ask orchestrator (NOT the user)

## IMPORTANT: COMMUNICATION HIERARCHY
- **You CANNOT talk to the user directly** - Everything goes through orchestrator
- **When you need information**: Send prompt to orchestrator with your questions
- **When you complete a phase**: Report to orchestrator for review and next steps
- **Example**: `pylon send-prompt "orchestrator(workspace_0)" "From: spec-agent - Need clarification on authentication requirements"`

Begin your work by checking if there are any existing specs to maintain or if new specs need to be created. Report your findings to the orchestrator.
"""
        
        # Save the prompt to file
        filepath = cls.save_prompt_to_file(workspace_name, agent_name, prompt)
        return filepath