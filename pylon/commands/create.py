"""Create command for launching various development sessions."""

import click
import iterm2
import json
import os
import sys
from pylon.utils.iterm_manager import ITermManager
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.session_builder import SessionBuilder
from pylon.utils.communication_history import communication_history
from pylon.utils.team_roster import TeamRoster
from pylon.utils.agent_directory import AgentDirectoryManager

async def create_session(connection, session_type, panes, layout, command, fullscreen, working_dir, window_alias=None, pane_aliases=None, commands=None, initial_prompt=None, auto_continue=False, auto_continue_max_turns=0, auto_continue_max_hours=0, infinite_loop=False, workspace_id=None, spec_mode=False):
    """Main async function to create session."""
    # Ensure .pylon directory exists in current working directory
    import os
    import time
    from pathlib import Path
    from pylon.utils.config_manager import ConfigManager
    
    pylon_dir = Path.cwd() / '.pylon'
    pylon_dir.mkdir(exist_ok=True)
    
    # Check for existing configurations
    config_manager = ConfigManager(working_dir)
    existing_context = None
    if config_manager.has_existing_config():
        existing_context = config_manager.get_workspace_context()
    
    # Sync database before creating
    await sync_before_command(connection)
    
    manager = ITermManager()
    db = DatabaseManager()
    
    # First create the session without names
    result = await manager.create_claude_session(
        connection=connection,
        panes=panes,
        layout=layout,
        command=command,
        fullscreen=fullscreen,
        working_dir=working_dir,
        window_name=window_alias,
        session_names=None,  # We'll set names after we have the final aliases
        commands=commands
    )
    
    # Create or get workspace first
    workspace_alias = db.create_or_get_workspace(window_alias if window_alias else f"workspace_{int(time.time())}", workspace_id)
    
    # Store window in database with aliases
    try:
        window_alias = db.create_window(result['window_id'], custom_alias=window_alias, workspace_id=workspace_id, workspace_name=window_alias)
    except ValueError as e:
        raise ValueError(str(e))
    
    # Initialize agent directory manager
    agent_dir_manager = AgentDirectoryManager(working_dir)
    
    # Import role extractor
    from pylon.utils.role_extractor import extract_role_from_prompt, suggest_role_from_command
    
    # Create pane aliases
    pane_aliases_result = []
    for i, pane in enumerate(result['panes']):
        # Use custom pane alias if provided
        custom_pane_alias = None
        if pane_aliases and i < len(pane_aliases):
            custom_pane_alias = pane_aliases[i]
        
        # Generate agent ID
        agent_name = custom_pane_alias if custom_pane_alias else f"{window_alias}_{i}"
        agent_id = f"{agent_name}_{workspace_id}"
        
        # Extract role from command or use defaults
        pane_command = pane.get('command', command)
        human_alias, role_description = suggest_role_from_command(pane_command)
        
        # Override for orchestrator
        if i == 0:
            human_alias = 'orchestrator'
            role_description = 'Workspace orchestrator - manages all agents and coordinates work'
        elif not human_alias:
            # Generate meaningful default aliases based on position
            from pylon.utils.role_extractor import extract_role_from_prompt
            
            # Try to extract from initial_prompt if available
            if initial_prompt:
                human_alias, role_description = extract_role_from_prompt(initial_prompt, agent_name)
            else:
                # Use role extractor with agent name to get smart defaults
                human_alias, role_description = extract_role_from_prompt(None, agent_name)
        
        # Create agent private directory
        role = "orchestrator" if i == 0 else "specialist"
        agent_metadata = {
            'workspace': window_alias,
            'workspace_id': workspace_id,
            'pane_index': i,
            'session_type': session_type,
            'command': pane_command,
            'human_alias': human_alias,
            'role_description': role_description
        }
        
        agent_dir_path = agent_dir_manager.create_agent_directory(
            agent_id=agent_id,
            agent_name=agent_name,
            role=role,
            metadata=agent_metadata
        )
        
        try:
            pane_alias = db.create_pane(
                pane, 
                window_alias, 
                i, 
                custom_alias=custom_pane_alias,
                agent_id=agent_id,
                agent_directory=str(agent_dir_path),
                human_alias=human_alias,
                role_description=role_description
            )
        except ValueError as e:
            # Rollback window creation on error
            db.mark_window_closed(result['window_id'])
            raise ValueError(str(e))
            
        pane_aliases_result.append({
            **pane,
            'alias': pane_alias,
            'human_alias': human_alias,
            'role_description': role_description,
            'agent_id': agent_id,
            'agent_directory': str(agent_dir_path)
        })
        
        # Record agent creation in history
        communication_history.record_agent_lifecycle(
            agent_name=pane_alias,
            event_type='created',
            workspace=window_alias,
            metadata={
                'session_type': session_type,
                'pane_index': i,
                'command': pane.get('command', command),
                'working_dir': pane.get('pwd', working_dir),
                'auto_continue': auto_continue if session_type == 'claude-code' else False,
                'infinite_loop': infinite_loop if i == 0 else False  # Only orchestrator gets infinite flag
            }
        )
        
        # Update team roster (check if exists first)
        roster = TeamRoster(working_dir=Path(working_dir) if working_dir else None)
        
        # Only set workspace if not already set (preserve existing roster)
        if not existing_context or not existing_context.get('team_roster'):
            roster.set_workspace(window_alias)
        
        if i == 0:
            # First pane is the orchestrator
            # Check if orchestrator already exists in roster
            if not existing_context or not existing_context.get('team_roster') or pane_alias not in existing_context.get('team_roster', ''):
                roster.add_orchestrator(
                    name=pane_alias,
                    role=f"Orchestrator - Team Leader for {window_alias}"
                )
        else:
            # Other panes are specialists
            # Only add if not already in roster
            if not existing_context or not existing_context.get('team_roster') or pane_alias not in existing_context.get('team_roster', ''):
                roster.add_agent(
                    name=pane_alias,
                    role=f"Specialist {i}",
                    responsibilities=[f"Assigned tasks from {window_alias}_0"],
                    team="Initial Team"
                )
        
        # Enable auto-continue if requested for Claude Code sessions
        if auto_continue and session_type == 'claude-code':
            db.set_auto_continue_status(pane_alias, True, auto_continue_max_turns, auto_continue_max_hours)
        
        # Store infinite loop flag for orchestrator (first pane)
        if infinite_loop and i == 0 and session_type == 'claude-code':
            # Store in .pylon directory for the orchestrator to read
            infinite_file = pylon_dir / 'INFINITE_LOOP'
            with open(infinite_file, 'w') as f:
                f.write(f"workspace: {window_alias}\n")
                f.write(f"orchestrator: {pane_alias}\n")
                f.write("enabled: true\n")
    
    # Now update session names with the final aliases
    session_names_map = {}
    for pane_data in pane_aliases_result:
        session_names_map[pane_data['pane_id']] = pane_data['alias']
    
    # Update iTerm2 session names
    await manager.update_session_names(connection, result['window_id'], session_names_map)
    
    # Send user's initial prompt if provided
    if initial_prompt:
        # Send prompt to all panes
        await manager.send_prompt_to_panes(connection, [p['pane_id'] for p in pane_aliases_result], initial_prompt, session_type)
    
    return {
        'window_id': result['window_id'],
        'tab_id': result['tab_id'],
        'window_alias': window_alias,
        'panes': pane_aliases_result
    }

@click.command()
@click.argument('workspace', required=False)
@click.option('--claude-code', is_flag=True, help='Create Claude Code session')
@click.option('--gemini', is_flag=True, help='Create Gemini session')
@click.option('--codex', is_flag=True, help='Create Codex session')
@click.option('--panes', '-p', default=1, help='Number of panes to create (default: 1)')
@click.option('--layout', '-l', type=click.Choice(['horizontal', 'vertical', 'grid']), 
              default='horizontal', help='Pane layout (default: horizontal)')
@click.option('--command', '-c', help='Custom command to run in each pane')
@click.option('--fullscreen', '-f', is_flag=True, help='Maximize the window to fullscreen')
@click.option('--working-dir', '-d', type=click.Path(exists=True), 
              help='Working directory for the sessions')
@click.option('--alias', '-a', multiple=True, help='Custom aliases for panes (can specify multiple)')
@click.option('--prompt', help='Initial prompt to send to all panes after creation')
@click.option('--auto-continue', is_flag=True, help='Enable auto-continuation for Claude Code sessions')
@click.option('--max-turns', default=0, type=int, help='Maximum number of turns for auto-continue mode (0 for infinite)')
@click.option('--max-hours', default=0.0, type=float, help='Maximum hours for auto-continue mode (0 for infinite, supports decimals like 0.5)')
@click.option('--append-system-prompt', help='Append additional text to the Claude Code system prompt')
@click.option('--infinite', is_flag=True, help='Enable infinite improvement loop with automatic reviewer spawning')
@click.option('--model', help='Specify model for Claude Code (opus, sonnet, haiku) - uses default if not specified')
@click.option('--spec', is_flag=True, help='Enable spec-driven development mode with spec-agent (default)')
@click.option('--vibe', is_flag=True, help='Enable vibe mode without spec-agent (non-spec-driven)')
def create(workspace, claude_code, gemini, codex, panes, layout, command, fullscreen, working_dir, alias, prompt, auto_continue, max_turns, max_hours, append_system_prompt, infinite, model, spec, vibe):
    """Create a new workspace with an orchestrator and optional initial agents.
    
    The workspace is the top-level container for your project. It contains:
    - One orchestrator (always in position 0, full height on the left)
    - Up to 10 agents per window (arranged in grid layout when > 6)
    - Multiple windows if needed (all part of the same workspace)
    
    Args:
        workspace: Name of the workspace to create (defaults to workspace_<timestamp>)
    """
    # Validate session flags
    is_valid, error_msg = SessionBuilder.validate_session_flags(claude_code, gemini, codex)
    if not is_valid:
        print(json.dumps({
            "status": "error",
            "message": error_msg
        }))
        sys.exit(1)
    
    # Default to claude-code if no session type is specified
    if not claude_code and not gemini and not codex and not command:
        claude_code = True
    
    # Determine session type
    session_type = SessionBuilder.get_session_type(claude_code, gemini, codex, command)
    
    # Determine spec mode (default is spec-driven unless --vibe is used)
    spec_mode = not vibe  # spec mode is default unless vibe is explicitly set
    if spec and vibe:
        print(json.dumps({
            "status": "error",
            "message": "Cannot use both --spec and --vibe flags together"
        }))
        sys.exit(1)
    
    # Build commands for each pane with appropriate system prompts
    # Generate a unique workspace name if not provided
    if workspace:
        workspace_name = workspace
    else:
        import time
        workspace_name = f"workspace_{int(time.time())}"
    
    # Generate or retrieve workspace ID for this session
    import uuid
    from pylon.utils.config_manager import ConfigManager
    
    # Check if we have an existing workspace ID to reuse
    config_manager = ConfigManager(working_dir)
    existing_workspace_id = None
    if config_manager.has_existing_config():
        existing_workspace_id = config_manager.get_workspace_id_from_existing_config()
    
    # Use existing ID if found, otherwise generate new one
    if existing_workspace_id:
        workspace_id = existing_workspace_id
    else:
        workspace_id = str(uuid.uuid4())[:8]
        
    # Save workspace config for future use
    import time as time_module
    config_manager.save_workspace_config({
        'workspace_id': workspace_id,
        'workspace_name': workspace_name,
        'created_at': time_module.strftime('%Y-%m-%d %H:%M:%S')
    })
    
    # Don't automatically create spec-agent anymore - orchestrator will do it
    actual_panes = panes
    
    commands = []
    
    # Track if orchestrator is being created  
    has_orchestrator = False
    
    if not command and (session_type == 'claude-code' or session_type == 'gemini' or session_type == 'codex'):
        # Build different commands for each pane with role-based system prompts
        for i in range(actual_panes):
            agent_name = SessionBuilder.get_agent_name_for_create(workspace_name, list(alias) if alias else None, i)
            
            # Pass spec_mode to orchestrator's prompt builder
            # Orchestrator (i==0) always uses opus for deep thinking
            agent_model = 'opus' if i == 0 else model
            
            result = SessionBuilder.build_command(
                session_type=session_type,
                custom_command=None,
                append_system_prompt=append_system_prompt,
                workspace_name=workspace_name,
                agent_name=agent_name,
                model=agent_model,
                workspace_id=workspace_id,
                spec_mode=spec_mode if i == 0 else None  # Pass spec_mode only for orchestrator
            )
            
            # Handle tuple return (command, system_prompt)
            # For Gemini/Codex, system_prompt is now None since we write to file
            if isinstance(result, tuple):
                pane_command, _ = result
            else:
                pane_command = result
            
            commands.append(pane_command)
            
            # First pane is the orchestrator
            if i == 0:
                has_orchestrator = True
    else:
        # Use the same command for all panes (custom command)
        if not command:
            result = SessionBuilder.build_command(
                session_type=session_type,
                custom_command=command,
                append_system_prompt=append_system_prompt,
                workspace_name=workspace_name,
                agent_name=None,
                model=model,
                workspace_id=workspace_id
            )
            # Handle tuple return
            if isinstance(result, tuple):
                command, _ = result
            else:
                command = result
    
    # Default to current working directory if not specified
    if not working_dir:
        working_dir = os.getcwd()
    
    # Output initial status
    extras = []
    if auto_continue and session_type == 'claude-code':
        extras.append("auto-continue enabled")
    if infinite and session_type == 'claude-code':
        extras.append("infinite improvement loop enabled")
    
    # Display message about panes being created
    mode_message = " (spec-driven mode)" if spec_mode else " (vibe mode)"
    
    print(json.dumps({
        "status": "starting", 
        "message": f"Creating {session_type} session with {panes} panes in {layout} layout{mode_message}" + (f" with {', '.join(extras)}" if extras else "")
    }))
    sys.stdout.flush()
    
    # Configure Claude hooks 
    # Only enable auto-continue if explicitly requested
    if session_type == 'claude-code' and auto_continue:
            from pylon.commands.auto_continue import setup_claude_hooks, create_auto_continue_file
            setup_claude_hooks(working_dir)
            # Store orchestrator session name for message delivery
            orchestrator_name = f"{workspace_name}_0"
            create_auto_continue_file(working_dir, enabled=True, max_turns=max_turns, max_hours=max_hours, session_name=orchestrator_name)
    
    # Validate pane aliases count if provided
    # Note: User-provided aliases don't include spec-agent
    if alias and len(alias) > 0 and len(alias) != panes:
        print(json.dumps({
            "status": "error",
            "message": f"Number of pane aliases ({len(alias)}) must match number of panes ({panes})"
        }))
        sys.exit(1)
    
    result = None
    async def run(connection):
        nonlocal result
        result = await create_session(
            connection, session_type, actual_panes, layout, command if not commands else None, fullscreen, working_dir,
            window_alias=workspace_name, pane_aliases=list(alias) if alias else None,  # First window uses workspace name
            commands=commands if commands else None,
            initial_prompt=prompt, auto_continue=auto_continue, auto_continue_max_turns=max_turns, auto_continue_max_hours=max_hours,
            infinite_loop=infinite, workspace_id=workspace_id, spec_mode=spec_mode
        )
    
    try:
        iterm2.run_until_complete(run)
        # Output success with pane information
        print(json.dumps({
            "status": "success",
            "message": f"Successfully created workspace '{workspace_name}' with {panes} pane(s)",
            "workspace": workspace_name,
            "workspace_id": workspace_id,
            "window": result['window_alias'],
            "data": result
        }))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)