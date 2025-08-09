"""Standard input/output command for programmatic interaction."""

import click
import json
import sys
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
import iterm2

@click.group()
def stdio():
    """Commands for programmatic interaction via stdin/stdout."""
    pass

@stdio.command()
@click.argument('session_id')
@click.option('--transcript-path', help='Transcript path for fallback matching')
def check_watch(session_id, transcript_path):
    """Check if a session is being watched."""
    db = DatabaseManager()
    
    # Find pane by session_id
    panes = db.get_active_sessions()
    for window in panes:
        for pane in window.get('panes', []):
            if pane['pane_id'] == session_id:
                result = {
                    "session_id": session_id,
                    "alias": pane['alias'],
                    "watch_enabled": bool(pane.get('watch_enabled', False))
                }
                print(json.dumps(result))
                return
    
    # If not found by session_id and transcript_path is provided, try fuzzy matching
    if transcript_path:
        # Extract the UUID from the transcript path (last part before .jsonl)
        import re
        match = re.search(r'([a-f0-9-]{36})\.jsonl$', transcript_path)
        if match:
            uuid_part = match.group(1)
            # Try to find a pane with this UUID in its session_id
            for window in panes:
                for pane in window.get('panes', []):
                    if uuid_part in pane['pane_id']:
                        result = {
                            "session_id": session_id,
                            "alias": pane['alias'],
                            "watch_enabled": bool(pane.get('watch_enabled', False)),
                            "matched_by": "transcript_uuid"
                        }
                        print(json.dumps(result))
                        return
    
    # Try to find any Claude Code session in the current directory that's watched
    import os
    current_dir = os.getcwd()
    for window in panes:
        for pane in window.get('panes', []):
            # Check if it's a Claude Code session in the same directory
            if (pane.get('pwd') == current_dir and 
                'claude' in pane.get('command', '').lower() and
                bool(pane.get('watch_enabled', False))):
                result = {
                    "session_id": session_id,
                    "alias": pane['alias'],
                    "watch_enabled": True,
                    "matched_by": "directory_and_command"
                }
                print(json.dumps(result))
                return
    
    # Session not found
    result = {
        "session_id": session_id,
        "watch_enabled": False,
        "error": "Session not found"
    }
    print(json.dumps(result))

@stdio.command()
@click.argument('session_id')
def update_activity(session_id):
    """Update last activity timestamp for a session."""
    db = DatabaseManager()
    
    # Find pane by session_id
    panes = db.get_active_sessions()
    for window in panes:
        for pane in window.get('panes', []):
            if pane['pane_id'] == session_id:
                db.update_last_activity(pane['alias'])
                result = {
                    "session_id": session_id,
                    "alias": pane['alias'],
                    "status": "updated"
                }
                print(json.dumps(result))
                return
    
    # Session not found
    result = {
        "session_id": session_id,
        "error": "Session not found"
    }
    print(json.dumps(result))
    sys.exit(1)

if __name__ == "__main__":
    stdio()