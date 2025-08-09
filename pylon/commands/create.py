"""Create command for launching various development sessions."""

import click
import iterm2
import json
import os
import sys
from pylon.utils.iterm_manager import ITermManager
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command

async def create_session(connection, session_type, panes, layout, command, fullscreen, working_dir, window_alias=None, pane_aliases=None, commands=None, initial_prompt=None, watch=False, watch_max_turns=0, watch_max_hours=0):
    """Main async function to create session."""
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
    
    # Store in database with aliases
    try:
        window_alias = db.create_window(result['window_id'], custom_alias=window_alias)
    except ValueError as e:
        raise ValueError(str(e))
    
    # Create pane aliases
    pane_aliases_result = []
    for i, pane in enumerate(result['panes']):
        # Use custom pane alias if provided
        custom_pane_alias = None
        if pane_aliases and i < len(pane_aliases):
            custom_pane_alias = pane_aliases[i]
        
        try:
            pane_alias = db.create_pane(pane, window_alias, i, custom_alias=custom_pane_alias)
        except ValueError as e:
            # Rollback window creation on error
            db.mark_window_closed(result['window_id'])
            raise ValueError(str(e))
            
        pane_aliases_result.append({
            **pane,
            'alias': pane_alias
        })
        
        # Enable watch if requested for Claude Code sessions
        if watch and session_type == 'claude-code':
            db.set_watch_status(pane_alias, True, watch_max_turns, watch_max_hours)
    
    # Now update session names with the final aliases
    session_names_map = {}
    for pane_data in pane_aliases_result:
        session_names_map[pane_data['pane_id']] = pane_data['alias']
    
    # Update iTerm2 session names
    await manager.update_session_names(connection, result['window_id'], session_names_map)
    
    # Send initial prompt if provided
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
@click.argument('window_alias', required=False)
@click.option('--claude-code', is_flag=True, help='Create Claude Code session')
@click.option('--gemini', is_flag=True, help='Create Gemini session')
@click.option('--panes', '-p', default=1, help='Number of panes to create (default: 1)')
@click.option('--layout', '-l', type=click.Choice(['horizontal', 'vertical', 'grid']), 
              default='horizontal', help='Pane layout (default: horizontal)')
@click.option('--command', '-c', help='Custom command to run in each pane')
@click.option('--fullscreen', '-f', is_flag=True, help='Maximize the window to fullscreen')
@click.option('--working-dir', '-d', type=click.Path(exists=True), 
              help='Working directory for the sessions')
@click.option('--alias', '-a', multiple=True, help='Custom aliases for panes (can specify multiple)')
@click.option('--prompt', help='Initial prompt to send to all panes after creation')
@click.option('--watch', is_flag=True, help='Enable auto-continuation for Claude Code sessions')
@click.option('--max-turns', default=0, type=int, help='Maximum number of turns for watch mode (0 for infinite)')
@click.option('--max-hours', default=0.0, type=float, help='Maximum hours for watch mode (0 for infinite, supports decimals like 0.5)')
def create(window_alias, claude_code, gemini, panes, layout, command, fullscreen, working_dir, alias, prompt, watch, max_turns, max_hours):
    """Create various development sessions with iTerm2."""
    # Validate only one session type is specified
    if claude_code and gemini:
        print(json.dumps({
            "status": "error",
            "message": "Cannot specify both --claude-code and --gemini"
        }))
        sys.exit(1)
    
    # Default to claude-code if no session type is specified
    if not claude_code and not gemini:
        claude_code = True
    
    # Set default command based on session type
    if claude_code and not command:
        command = 'claude --dangerously-skip-permissions'
    elif gemini and not command:
        command = 'gemini'
    
    # Default to current working directory if not specified
    if not working_dir:
        working_dir = os.getcwd()
    
    # Determine session type
    if claude_code:
        session_type = 'claude-code'
    elif gemini:
        session_type = 'gemini'
    else:
        session_type = 'custom'
    
    # Output initial status
    print(json.dumps({
        "status": "starting", 
        "message": f"Creating {session_type} session with {panes} panes in {layout} layout" + (" with watch enabled" if watch and session_type == 'claude-code' else "")
    }))
    sys.stdout.flush()
    
    # Configure Claude hooks if watch is enabled
    if watch and session_type == 'claude-code':
        from pylon.commands.watch import setup_claude_hooks, create_watch_file
        setup_claude_hooks(working_dir)
        create_watch_file(working_dir, enabled=True, max_turns=max_turns, max_hours=max_hours)
    
    # Validate pane aliases count if provided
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
            connection, session_type, panes, layout, command, fullscreen, working_dir,
            window_alias=window_alias, pane_aliases=list(alias) if alias else None,
            initial_prompt=prompt, watch=watch, watch_max_turns=max_turns, watch_max_hours=max_hours
        )
    
    try:
        iterm2.run_until_complete(run)
        # Output success with pane information
        print(json.dumps({
            "status": "success",
            "message": f"Successfully created {session_type} session",
            "codename": result['window_alias'],
            "data": result
        }))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)