"""Hook command for Claude Code integration."""

import click
import json
import sys
from pathlib import Path
from datetime import datetime

@click.group()
def hook():
    """Commands for Claude Code hook integration."""
    pass

def log_debug(message):
    """Log debug information to a file."""
    log_file = Path.home() / '.pylon' / 'hook_debug.log'
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, 'a') as f:
        f.write(f"[{datetime.now().isoformat()}] {message}\n")

@hook.command()
def claude_stop():
    """Handle Claude Code Stop events for watch functionality."""
    # Read input from stdin
    try:
        input_data = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        log_debug(f"Error: Invalid JSON input: {e}")
        sys.exit(1)
    
    hook_event_name = input_data.get("hook_event_name", "")
    stop_hook_active = input_data.get("stop_hook_active", False)
    cwd = input_data.get("cwd", ".")
    
    log_debug(f"Hook triggered: event={hook_event_name}, cwd={cwd}, stop_hook_active={stop_hook_active}")
    
    # Only process Stop events
    if hook_event_name != "Stop":
        sys.exit(0)
    
    # Trigger workspace completion check when agent stops
    try:
        from pylon.utils.session_monitor import session_monitor
        from pylon.utils.db_manager import DatabaseManager
        
        # Try to determine which session is stopping based on cwd
        db = DatabaseManager()
        sessions = db.get_active_sessions()
        
        for session in sessions:
            for pane in session.get('panes', []):
                if pane.get('pwd') == cwd:
                    session_id = pane['alias']
                    log_debug(f"Agent {session_id} is stopping, updating state to idle")
                    # Mark session as idle which will trigger workspace check
                    session_monitor.update_session_state(session_id, 'idle')
                    break
    except Exception as e:
        log_debug(f"Error triggering workspace check: {e}")
    
    # Check if there's a .pylon_watch file in the current directory
    watch_file = Path(cwd) / '.pylon_watch'
    if watch_file.exists():
        log_debug(f"Found watch file: {watch_file}, stop_hook_active={stop_hook_active}")
        try:
            with open(watch_file, 'r') as f:
                watch_data = json.load(f)
                
                if watch_data.get('enabled', False):
                    max_turns = watch_data.get('max_turns', 0)
                    current_turn_count = watch_data.get('current_turn_count', 0)
                    max_hours = watch_data.get('max_hours', 0)
                    watch_start_time = watch_data.get('watch_start_time')
                    session_name = watch_data.get('session_name')
                    
                    # Check for pause status
                    pause_file = Path(cwd) / '.pylon_pause'
                    if pause_file.exists():
                        with open(pause_file, 'r') as f:
                            pause_data = json.load(f)
                        resume_at = datetime.fromisoformat(pause_data.get('resume_at'))
                        if datetime.now() < resume_at:
                            log_debug("Session is paused, allowing stop")
                            sys.exit(0)
                    
                    # Check continuation strategy
                    strategy_file = Path(cwd) / '.pylon_continue_strategy'
                    if strategy_file.exists():
                        with open(strategy_file, 'r') as f:
                            strategy_data = json.load(f)
                        
                        strategy = strategy_data.get('strategy', 'orchestrator-controlled')
                        
                        # For manual strategy, always stop unless explicitly requested
                        if strategy == 'manual':
                            request_file = Path(cwd) / '.pylon_continue_request'
                            if not request_file.exists():
                                log_debug("Manual strategy without request, allowing stop")
                                sys.exit(0)
                            else:
                                # Check and consume request
                                with open(request_file, 'r') as f:
                                    request_data = json.load(f)
                                requested_turns = request_data.get('requested_turns', 0)
                                if requested_turns > 0:
                                    request_data['requested_turns'] = requested_turns - 1
                                    if request_data['requested_turns'] <= 0:
                                        request_file.unlink()
                                    else:
                                        with open(request_file, 'w') as f:
                                            json.dump(request_data, f, indent=2)
                    
                    # Check if we've reached max turns (0 means infinite)
                    if max_turns > 0 and current_turn_count >= max_turns:
                        log_debug(f"Reached max turns ({current_turn_count}/{max_turns}), allowing stop")
                        sys.exit(0)
                    
                    # Check if we've reached max hours (0 means infinite)
                    if max_hours > 0 and watch_start_time:
                        from datetime import datetime
                        start_time = datetime.fromisoformat(watch_start_time)
                        elapsed_hours = (datetime.now() - start_time).total_seconds() / 3600
                        if elapsed_hours >= max_hours:
                            log_debug(f"Reached max hours ({elapsed_hours:.2f}/{max_hours}), allowing stop")
                            sys.exit(0)
                    
                    # Increment turn count and update watch file
                    new_turn_count = current_turn_count + 1
                    watch_data['current_turn_count'] = new_turn_count
                    
                    # Write updated watch file
                    with open(watch_file, 'w') as wf:
                        json.dump(watch_data, wf, indent=2)
                    
                    # Build status message
                    status_parts = []
                    if max_turns > 0:
                        status_parts.append(f"turn {new_turn_count}/{max_turns}")
                    if max_hours > 0 and watch_start_time:
                        elapsed_hours = (datetime.now() - datetime.fromisoformat(watch_start_time)).total_seconds() / 3600
                        status_parts.append(f"hour {elapsed_hours:.2f}/{max_hours}")
                    status_msg = f" ({', '.join(status_parts)})" if status_parts else " (infinite)"
                    
                    # Check if there are queued messages
                    from pylon.utils.message_queue import message_queue
                    import os
                    
                    # Try to get the current session name from environment or watch data
                    session_name = watch_data.get('session_name') or os.environ.get('PYLON_SESSION_NAME')
                    
                    if session_name:
                        queue_size = message_queue.get_queue_size(session_name)
                        if queue_size > 0:
                            # Deliver queued messages
                            batched_message = message_queue.prepare_batch_delivery(session_name)
                            if batched_message:
                                log_debug(f"Delivering {queue_size} queued messages to {session_name}")
                                output = {
                                    "decision": "block",
                                    "reason": "continue",
                                    "append_user_message": batched_message
                                }
                                print(json.dumps(output))
                                sys.exit(0)
                    
                    log_debug(f"Watch is enabled, blocking stop{status_msg}")
                    output = {
                        "decision": "block",
                        "reason": "continue"
                    }
                    print(json.dumps(output))
                    sys.exit(0)
                else:
                    log_debug("Watch file exists but watch is disabled")
        except Exception as e:
            log_debug(f"Error reading watch file: {e}")
    
    # Allow stopping
    log_debug("No watch file or watch disabled, allowing stop")
    sys.exit(0)

if __name__ == "__main__":
    hook()