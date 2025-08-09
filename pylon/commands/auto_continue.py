"""Auto-continue commands for automated session continuation and monitoring."""

import click
import json
import sys
import os
from pathlib import Path
from datetime import datetime
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.session_monitor import session_monitor
import iterm2

async def sync_and_auto_continue(connection, alias, enable, max_turns=0, max_hours=0):
    """Sync database and set auto-continue status."""
    await sync_before_command(connection)
    
    db = DatabaseManager()
    
    # Check if pane exists
    pane = db.get_pane_by_alias(alias)
    if not pane:
        raise ValueError(f"No active pane found with alias: {alias}")
    
    # Set auto-continue status
    if enable:
        success = db.set_auto_continue_status(alias, enable, max_turns, max_hours)
    else:
        success = db.set_auto_continue_status(alias, enable)
    if not success:
        raise ValueError(f"Failed to update auto-continue status for {alias}")
    
    return pane

def setup_claude_hooks(working_dir=None):
    """Set up Claude Code hooks for auto-continue functionality in the appropriate directory."""
    if working_dir:
        cwd = Path(working_dir)
    else:
        cwd = Path.cwd()
    
    # Create .claude directory in the working directory
    claude_dir = cwd / '.claude'
    claude_dir.mkdir(parents=True, exist_ok=True)
    
    # Use settings.local.json to avoid committing to version control
    settings_path = claude_dir / 'settings.local.json'
    
    # Read current settings
    settings = {}
    if settings_path.exists():
        with open(settings_path, 'r') as f:
            try:
                settings = json.load(f)
            except json.JSONDecodeError:
                settings = {}
    
    # Ensure hooks section exists
    if 'hooks' not in settings:
        settings['hooks'] = {}
    
    # Add Stop hook
    if 'Stop' not in settings['hooks']:
        settings['hooks']['Stop'] = []
    
    # Remove any existing hooks first to avoid duplicates
    settings['hooks']['Stop'] = []
    
    # Use pylon command instead of Python script
    hook_command = "pylon hook claude-stop"
    
    # Add our hook
    settings['hooks']['Stop'].append({
        "hooks": [{
            "type": "command",
            "command": hook_command
        }]
    })
    
    # Write updated settings
    with open(settings_path, 'w') as f:
        json.dump(settings, f, indent=2)
    
    return True

def create_auto_continue_file(working_dir=None, enabled=True, max_turns=0, current_turn_count=0, max_hours=0, auto_continue_start_time=None, session_name=None):
    """Create or update .pylon_watch file in the working directory."""
    if working_dir:
        cwd = Path(working_dir)
    else:
        cwd = Path.cwd()
    
    auto_continue_file = cwd / '.pylon_watch'
    auto_continue_data = {
        'enabled': enabled,
        'max_turns': max_turns,
        'current_turn_count': current_turn_count,
        'max_hours': max_hours,
        'auto_continue_start_time': auto_continue_start_time or datetime.now().isoformat(),
        'created_at': datetime.now().isoformat(),
        'session_name': session_name  # Store session name for message delivery
    }
    
    with open(auto_continue_file, 'w') as f:
        json.dump(auto_continue_data, f, indent=2)
    
    return auto_continue_file

@click.command()
@click.argument('alias')
@click.option('--max-turns', default=0, type=int, help='Maximum number of turns (0 for infinite)')
@click.option('--max-hours', default=0.0, type=float, help='Maximum hours to run (0 for infinite, supports decimals like 0.5)')
def auto_continue(alias, max_turns, max_hours):
    """Enable automatic continuation for a Claude Code session."""
    result = None
    async def run(connection):
        nonlocal result
        result = await sync_and_watch(connection, alias, True, max_turns, max_hours)
    
    try:
        iterm2.run_until_complete(run)
        
        # Get the working directory for this pane
        working_dir = result.get('pwd', os.getcwd())
        
        # First, ensure Claude hooks are set up
        hooks_added = setup_claude_hooks(working_dir)
        
        # Create watch file in the working directory
        auto_continue_file = create_auto_continue_file(working_dir, enabled=True, max_turns=max_turns, max_hours=max_hours)
        
        # Build message with limits
        limits = []
        if max_turns > 0:
            limits.append(f"{max_turns} turns")
        if max_hours > 0:
            limits.append(f"{max_hours} hours")
        limit_msg = f" with max {' and '.join(limits)}" if limits else " (infinite)"
        
        response = {
            "status": "success",
            "message": f"Watch enabled for {alias}{limit_msg}",
            "data": {
                "alias": alias,
                "pane_id": result['pane_id'],
                "watch_enabled": True,
                "max_turns": max_turns,
                "max_hours": max_hours,
                "auto_continue_file": str(auto_continue_file)
            }
        }
        
        if hooks_added:
            response["message"] += " (Claude Code hooks configured)"
            response["hooks_configured"] = True
        
        print(json.dumps(response))
    except ValueError as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to enable watch: {str(e)}"
        }))
        sys.exit(1)

@click.command()
@click.argument('alias')
def disable_auto_continue(alias):
    """Disable automatic continuation for a Claude Code session."""
    result = None
    async def run(connection):
        nonlocal result
        result = await sync_and_watch(connection, alias, False)
    
    try:
        iterm2.run_until_complete(run)
        
        # Get the working directory for this pane
        working_dir = result.get('pwd', os.getcwd())
        
        # Update watch file to disabled
        auto_continue_file = create_auto_continue_file(working_dir, enabled=False)
        
        print(json.dumps({
            "status": "success",
            "message": f"Watch disabled for {alias}",
            "data": {
                "alias": alias,
                "pane_id": result['pane_id'],
                "watch_enabled": False,
                "auto_continue_file": str(auto_continue_file)
            }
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
            "message": f"Failed to disable watch: {str(e)}"
        }))
        sys.exit(1)