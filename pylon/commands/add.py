"""Add command for adding panes to existing windows."""

import click
import iterm2
import json
import sys
from pylon.utils.iterm_manager import ITermManager
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.session_builder import SessionBuilder
from pylon.utils.communication_history import communication_history
from pylon.utils.team_roster import TeamRoster
from pylon.utils.agent_directory import AgentDirectoryManager

async def add_pane_to_window(connection, window_alias, session_type, command, initial_prompt=None, watch=False, custom_alias=None, custom_role=None):
    """Add a pane to an existing window."""
    # Ensure .pylon directory exists in current working directory
    from pathlib import Path
    from pylon.utils.config_manager import ConfigManager
    
    pylon_dir = Path.cwd() / '.pylon'
    pylon_dir.mkdir(exist_ok=True)
    
    # Check for existing configurations
    config_manager = ConfigManager()
    existing_context = None
    if config_manager.has_existing_config():
        existing_context = config_manager.get_workspace_context()
    
    # Sync database before adding
    await sync_before_command(connection)
    
    manager = ITermManager()
    db = DatabaseManager()
    
    # Get window info from database
    window_info = db.get_window_by_alias(window_alias)
    if not window_info:
        raise ValueError(f"No active window found with alias: {window_alias}")
    
    # Get the app
    app = await iterm2.async_get_app(connection)
    
    # Find the window in iTerm2
    target_window = None
    for window in app.windows:
        if window.window_id == window_info['window_id']:
            target_window = window
            break
    
    if not target_window:
        raise ValueError(f"Window {window_alias} exists in database but not in iTerm2")
    
    # Get the current tab and sessions
    tab = target_window.current_tab
    existing_sessions = list(tab.sessions)
    
    if not existing_sessions:
        raise ValueError(f"No sessions found in window {window_alias}")
    
    # Get the last session to split from
    last_session = existing_sessions[-1]
    
    # Create new pane by splitting the last one
    new_session = await last_session.async_split_pane(vertical=True)
    
    # Get working directory from the first pane in the window
    sessions = db.get_active_sessions()
    window_pwd = None
    for session in sessions:
        if session['alias'] == window_alias and session['panes']:
            window_pwd = session['panes'][0]['pwd']
            break
    
    # Set working directory and run command
    if window_pwd:
        await new_session.async_send_text(f"cd {window_pwd}\n")
    await new_session.async_send_text(f"{command}\n")
    
    # Send user's initial prompt if provided
    if initial_prompt:
        import asyncio
        # Add delay for session to be ready
        if session_type == 'gemini':
            await asyncio.sleep(7)  # 6 seconds for auth + 1 second buffer
        elif session_type == 'codex':
            await asyncio.sleep(2)  # Codex needs less time
        elif 'claude' in command:
            await asyncio.sleep(2)  # Claude Code needs time to initialize
        else:
            await asyncio.sleep(1)
        
        # Check if it's Claude Code
        is_claude_code = 'claude' in command
        
        if session_type in ['gemini', 'codex'] or is_claude_code:
            # Send text instantly without character-by-character delays
            prompt_length = len(initial_prompt)
            
            # Send entire prompt at once for instant input
            await new_session.async_send_text(initial_prompt)
            
            # Add delay before return key based on prompt length
            if prompt_length > 5000:
                await asyncio.sleep(0.5)  # Longer delay for very long prompts
            elif prompt_length > 2000:
                await asyncio.sleep(0.3)  # Medium delay for long prompts
            elif prompt_length > 500:
                await asyncio.sleep(0.2)  # Standard delay for medium prompts
            else:
                await asyncio.sleep(0.1)  # Short delay for short prompts
            
            # Send return key
            await new_session.async_send_text("\r")
            
            # For very long prompts, send extra return to ensure execution
            if prompt_length > 3000:
                await asyncio.sleep(0.2)
                await new_session.async_send_text("\r")
        else:
            # For others, send text normally
            await new_session.async_send_text(initial_prompt)
            await new_session.async_send_text("\r")
    
    # Get the next pane index
    current_panes = db.get_active_sessions()
    max_index = -1
    for session in current_panes:
        if session['alias'] == window_alias:
            for pane in session['panes']:
                # Extract index from alias like "agent_0_2"
                pane_index = int(pane['alias'].split('_')[-1])
                max_index = max(max_index, pane_index)
    
    next_index = max_index + 1
    
    # Create pane info
    import os
    pane_info = {
        'pane_id': new_session.session_id,
        'window_id': window_info['window_id'],
        'tab_id': tab.tab_id,
        'command': command,
        'pwd': window_pwd or os.getcwd()
    }
    
    # Get workspace ID from window info
    workspace_id = db.get_workspace_id(window_alias)
    if not workspace_id:
        import time
        workspace_id = str(int(time.time()))[:8]
    
    # Import role extractor
    from pylon.utils.role_extractor import extract_role_from_prompt, suggest_role_from_command
    
    # Generate agent ID and create directory
    agent_name = f"{window_alias}_{next_index}"
    agent_id = f"{agent_name}_{workspace_id}"
    
    # Extract role from initial prompt or command
    human_alias, role_description = None, None
    
    # Use custom alias and role if provided
    if custom_alias:
        human_alias = custom_alias
        role_description = custom_role if custom_role else f'Agent with role: {custom_alias}'
    # Otherwise try to extract from initial prompt if provided
    elif initial_prompt:
        human_alias, role_description = extract_role_from_prompt(initial_prompt, agent_name)
    
    # If no role extracted, try from command
    if not human_alias:
        human_alias, role_description = suggest_role_from_command(command)
    
    # Default if still no role
    if not human_alias:
        human_alias = f'specialist-{next_index}'
        role_description = f'Specialist agent {next_index}'
    
    # Initialize agent directory manager
    agent_dir_manager = AgentDirectoryManager(window_pwd or os.getcwd())
    
    # Create agent private directory
    role = "specialist"  # All added agents are specialists
    agent_metadata = {
        'workspace': window_alias,
        'workspace_id': workspace_id,
        'pane_index': next_index,
        'session_type': session_type,
        'command': command,
        'watch_enabled': watch,
        'human_alias': human_alias,
        'role_description': role_description
    }
    
    agent_dir_path = agent_dir_manager.create_agent_directory(
        agent_id=agent_id,
        agent_name=agent_name,
        role=role,
        metadata=agent_metadata
    )
    
    # Add to database with agent info
    pane_alias = db.create_pane(
        pane_info, 
        window_alias, 
        next_index,
        agent_id=agent_id,
        agent_directory=str(agent_dir_path),
        human_alias=human_alias,
        role_description=role_description
    )
    
    # Record agent creation in history
    communication_history.record_agent_lifecycle(
        agent_name=pane_alias,
        event_type='created',
        workspace=window_alias,
        metadata={
            'session_type': session_type,
            'pane_index': next_index,
            'command': command,
            'working_dir': pane_info['pwd'],
            'watch_enabled': watch if session_type == 'claude-code' else False,
            'initial_prompt': initial_prompt[:100] if initial_prompt else None  # First 100 chars
        }
    )
    
    # Update team roster
    roster = TeamRoster(working_dir=Path(pane_info['pwd']))
    
    # Extract role and responsibilities from initial prompt if provided
    role = f"Specialist {next_index}"
    responsibilities = []
    if initial_prompt:
        # Try to extract meaningful role from prompt
        prompt_lower = initial_prompt.lower()
        if 'backend' in prompt_lower:
            role = "Backend Developer"
        elif 'frontend' in prompt_lower:
            role = "Frontend Developer"
        elif 'database' in prompt_lower:
            role = "Database Specialist"
        elif 'test' in prompt_lower:
            role = "Test Engineer"
        elif 'refactor' in prompt_lower:
            role = "Refactoring Specialist"
        elif 'debug' in prompt_lower or 'bug' in prompt_lower:
            role = "Debugging Specialist"
        elif 'review' in prompt_lower:
            role = "Code Reviewer"
        
        # Extract first sentence as main responsibility
        first_sentence = initial_prompt.split('.')[0] if '.' in initial_prompt else initial_prompt[:100]
        responsibilities = [first_sentence]
    
    roster.add_agent(
        name=pane_alias,
        role=role,
        responsibilities=responsibilities,
        team=window_alias  # Use workspace as team name
    )
    
    # Enable watch if requested
    if watch and session_type == 'claude-code':
        db.set_watch_status(pane_alias, True, max_turns, max_hours)
    
    return {
        'window_alias': window_alias,
        'new_pane': {
            'alias': pane_alias,
            'human_alias': human_alias,
            'role_description': role_description,
            'pane_id': new_session.session_id,
            'command': command,
            'pwd': pane_info['pwd'],
            'watch_enabled': watch and session_type == 'claude-code'
        }
    }

@click.command()
@click.argument('workspace')
@click.option('--claude-code', is_flag=True, help='Add Claude Code pane')
@click.option('--gemini', is_flag=True, help='Add Gemini pane')
@click.option('--codex', is_flag=True, help='Add Codex pane')
@click.option('--spec-agent', is_flag=True, help='Add spec-agent for spec-driven development')
@click.option('--command', '-c', help='Custom command to run in the new pane')
@click.option('--prompt', help='Initial prompt to send to the new pane after creation')
@click.option('--watch', is_flag=True, help='Enable auto-continuation for Claude Code sessions')
@click.option('--max-turns', default=0, type=int, help='Maximum number of turns for watch mode (0 for infinite)')
@click.option('--max-hours', default=0.0, type=float, help='Maximum hours for watch mode (0 for infinite, supports decimals like 0.5)')
@click.option('--append-system-prompt', help='Append additional text to the Claude Code system prompt')
@click.option('--model', help='Specify model for Claude Code (opus, sonnet, haiku) - uses default if not specified')
@click.option('--alias', help='Human-readable alias for the agent (e.g., backend-developer, designer)')
@click.option('--role', help='Role description for the agent')
def add(workspace, claude_code, gemini, codex, spec_agent, command, prompt, watch, max_turns, max_hours, append_system_prompt, model, alias, role):
    """Add a new pane to an existing window."""
    # Check for spec-agent flag
    if spec_agent:
        # Force claude-code for spec-agent
        claude_code = True
        # Override alias and role for spec-agent
        alias = 'spec-agent'
        role = 'Spec-driven development agent - manages requirements, design, and task planning'
        # Spec-agent should always use opus for deep thinking
        if not model:
            model = 'opus'
    
    # Validate session flags
    is_valid, error_msg = SessionBuilder.validate_session_flags(claude_code, gemini, codex)
    if not is_valid:
        print(json.dumps({
            "status": "error",
            "message": error_msg
        }))
        sys.exit(1)
    
    if not claude_code and not gemini and not codex and not command and not spec_agent:
        click.echo(json.dumps({
            "status": "error",
            "message": "Please specify either --claude-code, --gemini, --codex, --spec-agent, or --command"
        }))
        sys.exit(1)
    
    # Determine session type
    session_type = SessionBuilder.get_session_type(claude_code, gemini, codex, command)
    
    # Import layout manager and database
    from pylon.utils.layout_manager import LayoutManager
    from pylon.utils.db_manager import DatabaseManager
    
    db = DatabaseManager()
    
    # Get workspace info or handle legacy window
    workspace_info = db.get_workspace_info(workspace)
    if not workspace_info:
        # Check if this is actually an existing window (legacy support)
        window_info = db.get_window_by_alias(workspace)
        if window_info:
            # It's a legacy window - treat it as both workspace and window
            import uuid
            workspace_id = str(uuid.uuid4())[:8]
            workspace_info = {
                'workspace_id': workspace_id,
                'workspace_name': workspace
            }
            # Create workspace entry for this legacy window
            db.create_or_get_workspace(workspace, workspace_id)
            target_window = workspace
        else:
            print(json.dumps({
                "status": "error",
                "message": f"Workspace '{workspace}' not found. Create it first with 'pylon create {workspace}'"
            }))
            sys.exit(1)
    else:
        # Determine which window to add to
        target_window, should_create_new = LayoutManager.get_workspace_window_for_new_agent(workspace)
        
        if should_create_new:
            # All existing windows are full
            print(json.dumps({
                "status": "error",
                "message": f"Maximum agents (10) reached in current window. Please create a new window for workspace '{workspace}'"
            }))
            sys.exit(1)
    
    workspace_id = workspace_info['workspace_id']
    
    # Build command with system prompt
    if not command:
        agent_name = SessionBuilder.get_agent_name_for_add(target_window)
        
        # Check if this is being called by an orchestrator (no append_system_prompt means orchestrator is creating specialist)
        is_specialist = not append_system_prompt and not spec_agent
        
        # For spec-agent, build special prompt
        if spec_agent:
            result = SessionBuilder.build_command(
                session_type=session_type,
                custom_command=command,
                append_system_prompt=None,  # Spec-agent gets its own special prompt
                workspace_name=workspace,
                agent_name=agent_name,
                is_specialist=False,
                model=model,
                workspace_id=workspace_id,
                is_spec_agent=True  # Special flag for spec-agent
            )
        else:
            result = SessionBuilder.build_command(
                session_type=session_type,
                custom_command=command,
                append_system_prompt=append_system_prompt,
                workspace_name=workspace,
                agent_name=agent_name,
                is_specialist=is_specialist,
                model=model,
                workspace_id=workspace_id
            )
        
        # Handle tuple return (command, system_prompt)
        # For Gemini/Codex, system_prompt is now None since we write to file
        if isinstance(result, tuple):
            command, _ = result
        else:
            command = result
    
    # Output initial status
    print(json.dumps({
        "status": "starting",
        "message": f"Adding {session_type} agent to workspace '{workspace}' (window: {target_window})" + (" with watch enabled" if watch and session_type == 'claude-code' else "")
    }))
    sys.stdout.flush()
    
    # Configure Claude hooks if watch is enabled
    if watch and session_type == 'claude-code':
        from pylon.commands.watch import setup_claude_hooks, create_watch_file
        # Get working directory from first pane in the window
        db = DatabaseManager()
        sessions = db.get_active_sessions()
        working_dir = None
        for session in sessions:
            if session['alias'] == target_window and session['panes']:
                working_dir = session['panes'][0]['pwd']
                break
        setup_claude_hooks(working_dir)
        create_watch_file(working_dir, enabled=True, max_turns=max_turns, max_hours=max_hours)
    
    result = None
    async def run(connection):
        nonlocal result
        result = await add_pane_to_window(connection, target_window, session_type, command, 
                                         initial_prompt=prompt, watch=watch, 
                                         custom_alias=alias, custom_role=role)
    
    try:
        # Set higher recursion limit for Python 3.13
        if sys.version_info[:2] == (3, 13):
            sys.setrecursionlimit(10000)
        iterm2.run_until_complete(run)
        # Output success
        print(json.dumps({
            "status": "success",
            "message": f"Successfully added agent to workspace '{workspace}' (window: {target_window})",
            "data": result
        }))
    except ValueError as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)
    except RecursionError:
        print(json.dumps({
            "status": "error",
            "message": "Python 3.13 recursion error with iTerm2. Please try again or use a different Python version."
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to add pane: {str(e)}"
        }))
        sys.exit(1)