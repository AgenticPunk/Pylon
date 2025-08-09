"""List command for showing active sessions."""

import click
import json
import sys
from pylon.utils.db_manager import DatabaseManager

@click.command()
def list():
    """List all active Pylon sessions."""
    # Sync is now automatic before every command
    db = DatabaseManager()
    
    # Run async sync
    async def sync_and_list(connection):
        from pylon.utils.sync import sync_before_command
        await sync_before_command(connection)
    
    import iterm2
    iterm2.run_until_complete(sync_and_list)
    
    try:
        sessions = db.get_active_sessions()
        
        # Format sessions for output
        formatted_sessions = []
        for session in sessions:
            formatted_session = {
                "window_alias": session['alias'],
                "window_id": session['window_id'],
                "created_at": session['created_at'],
                "panes": []
            }
            
            for pane in session['panes']:
                pane_data = {
                    "alias": pane['alias'],
                    "pane_id": pane['pane_id'],
                    "command": pane['command'],
                    "pwd": pane['pwd'],
                    "watch_enabled": bool(pane.get('watch_enabled', False))
                }
                if pane_data['watch_enabled']:
                    pane_data['max_turns'] = pane.get('max_turns', 0)
                    pane_data['current_turn_count'] = pane.get('current_turn_count', 0)
                    pane_data['max_hours'] = pane.get('max_hours', 0)
                    pane_data['watch_start_time'] = pane.get('watch_start_time')
                formatted_session['panes'].append(pane_data)
            
            formatted_sessions.append(formatted_session)
        
        print(json.dumps({
            "status": "success",
            "message": f"Found {len(sessions)} active session(s)",
            "data": formatted_sessions
        }, indent=2))
        
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to list sessions: {str(e)}"
        }))
        sys.exit(1)