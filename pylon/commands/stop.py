"""Stop command for sending ESC key to iTerm2 sessions."""

import click
import iterm2
import json
import sys
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command

async def stop_session(connection, alias, all_panes=False):
    """Send ESC key to specific session(s)."""
    # Sync database before operation
    await sync_before_command(connection)
    
    db = DatabaseManager()
    app = await iterm2.async_get_app(connection)
    
    # Check if alias is a window or pane
    window_info = db.get_window_by_alias(alias)
    pane_info = db.get_pane_by_alias(alias)
    
    sessions_to_stop = []
    
    if window_info:
        # Window alias - get all panes if --all is specified
        if all_panes:
            sessions = db.get_active_sessions()
            for window in sessions:
                if window['alias'] == alias:
                    for pane in window['panes']:
                        sessions_to_stop.append(pane['pane_id'])
        else:
            raise ValueError(f"Window alias '{alias}' specified. Use --all flag to stop all panes in the window.")
    elif pane_info:
        # Single pane
        sessions_to_stop.append(pane_info['pane_id'])
    else:
        raise ValueError(f"No active session found with alias: {alias}")
    
    # Send ESC key to each session
    stopped_count = 0
    for session_id in sessions_to_stop:
        # Find the session in iTerm2
        for window in app.terminal_windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    if session.session_id == session_id:
                        # Send ESC key (ASCII 27)
                        await session.async_send_text("\x1b")
                        stopped_count += 1
                        break
    
    if stopped_count == 0:
        raise ValueError(f"Could not find any active iTerm2 sessions for alias: {alias}")
    
    return {
        "sessions_stopped": stopped_count,
        "alias": alias
    }

@click.command()
@click.argument('alias')
@click.option('--all', is_flag=True, help='Stop all panes in a window (required for window aliases)')
def stop(alias, all):
    """Send ESC key to stop running commands in iTerm2 session(s).
    
    ALIAS can be a window alias (requires --all) or a specific pane alias.
    """
    result = None
    async def run(connection):
        nonlocal result
        result = await stop_session(connection, alias, all_panes=all)
    
    try:
        iterm2.run_until_complete(run)
        
        print(json.dumps({
            "status": "success",
            "message": f"Sent ESC to {result['sessions_stopped']} session(s)",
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
            "message": f"Failed to stop session: {str(e)}"
        }))
        sys.exit(1)