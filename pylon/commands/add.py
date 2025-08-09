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

async def add_pane_to_window(connection, window_alias, session_type, command, initial_prompt=None, watch=False, gemini_system_prompt=None):
    """Add a pane to an existing window."""
    # Ensure .pylon directory exists in current working directory
    from pathlib import Path
    pylon_dir = Path.cwd() / '.pylon'
    pylon_dir.mkdir(exist_ok=True)
    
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
    
    # Send initial prompts
    import asyncio
    
    # For Gemini/Codex, send system prompt first
    if session_type in ['gemini', 'codex'] and gemini_system_prompt:
        # Different wait times for different CLIs
        if session_type == 'gemini':
            await asyncio.sleep(7)  # Wait for Gemini auth
        else:  # codex
            await asyncio.sleep(2)  # Codex needs less time
        await new_session.async_send_text(gemini_system_prompt)
        await asyncio.sleep(0.1)
        await new_session.async_send_text("\r")
        await asyncio.sleep(0.5)  # Small delay before user prompt
    
    # Send user's initial prompt if provided
    if initial_prompt:
        # Add delay for session to be ready (if not already delayed for Gemini/Codex)
        if session_type not in ['gemini', 'codex'] or not gemini_system_prompt:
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
    pane_info = {
        'pane_id': new_session.session_id,
        'window_id': window_info['window_id'],
        'tab_id': tab.tab_id,
        'command': command,
        'pwd': window_pwd or os.getcwd()
    }
    
    # Add to database
    import os
    pane_alias = db.create_pane(pane_info, window_alias, next_index)
    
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
    
    # Enable watch if requested
    if watch and session_type == 'claude-code':
        db.set_watch_status(pane_alias, True, max_turns, max_hours)
    
    return {
        'window_alias': window_alias,
        'new_pane': {
            'alias': pane_alias,
            'pane_id': new_session.session_id,
            'command': command,
            'pwd': pane_info['pwd'],
            'watch_enabled': watch and session_type == 'claude-code'
        }
    }

@click.command()
@click.argument('window_alias')
@click.option('--claude-code', is_flag=True, help='Add Claude Code pane')
@click.option('--gemini', is_flag=True, help='Add Gemini pane')
@click.option('--codex', is_flag=True, help='Add Codex pane')
@click.option('--command', '-c', help='Custom command to run in the new pane')
@click.option('--prompt', help='Initial prompt to send to the new pane after creation')
@click.option('--watch', is_flag=True, help='Enable auto-continuation for Claude Code sessions')
@click.option('--max-turns', default=0, type=int, help='Maximum number of turns for watch mode (0 for infinite)')
@click.option('--max-hours', default=0.0, type=float, help='Maximum hours for watch mode (0 for infinite, supports decimals like 0.5)')
@click.option('--append-system-prompt', help='Append additional text to the Claude Code system prompt')
@click.option('--model', help='Specify model for Claude Code (opus, sonnet, haiku) - uses default if not specified')
def add(window_alias, claude_code, gemini, codex, command, prompt, watch, max_turns, max_hours, append_system_prompt, model):
    """Add a new pane to an existing window."""
    # Validate session flags
    is_valid, error_msg = SessionBuilder.validate_session_flags(claude_code, gemini, codex)
    if not is_valid:
        print(json.dumps({
            "status": "error",
            "message": error_msg
        }))
        sys.exit(1)
    
    if not claude_code and not gemini and not codex and not command:
        click.echo(json.dumps({
            "status": "error",
            "message": "Please specify either --claude-code, --gemini, --codex, or --command"
        }))
        sys.exit(1)
    
    # Determine session type
    session_type = SessionBuilder.get_session_type(claude_code, gemini, codex, command)
    
    # Build command with system prompt
    gemini_system_prompt = None
    if not command:
        agent_name = SessionBuilder.get_agent_name_for_add(window_alias)
        
        # Check if this is being called by an orchestrator (no append_system_prompt means orchestrator is creating specialist)
        is_specialist = not append_system_prompt
        
        result = SessionBuilder.build_command(
            session_type=session_type,
            custom_command=command,
            append_system_prompt=append_system_prompt,
            workspace_name=window_alias,
            agent_name=agent_name,
            is_specialist=is_specialist,
            model=model
        )
        
        # Handle tuple return for Gemini
        if isinstance(result, tuple):
            command, gemini_system_prompt = result
        else:
            command = result
    
    # Output initial status
    print(json.dumps({
        "status": "starting",
        "message": f"Adding {session_type} pane to {window_alias}" + (" with watch enabled" if watch and session_type == 'claude-code' else "")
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
            if session['alias'] == window_alias and session['panes']:
                working_dir = session['panes'][0]['pwd']
                break
        setup_claude_hooks(working_dir)
        create_watch_file(working_dir, enabled=True, max_turns=max_turns, max_hours=max_hours)
    
    result = None
    async def run(connection):
        nonlocal result
        result = await add_pane_to_window(connection, window_alias, session_type, command, initial_prompt=prompt, watch=watch, gemini_system_prompt=gemini_system_prompt)
    
    try:
        iterm2.run_until_complete(run)
        # Output success
        print(json.dumps({
            "status": "success",
            "message": f"Successfully added pane to {window_alias}",
            "data": result
        }))
    except ValueError as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to add pane: {str(e)}"
        }))
        sys.exit(1)