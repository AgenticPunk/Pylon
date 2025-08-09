"""History command for viewing agent communication history."""

import click
import json
import sys
from datetime import datetime
from pylon.utils.communication_history import communication_history


def format_timestamp(timestamp_str):
    """Format ISO timestamp to human-readable format."""
    try:
        dt = datetime.fromisoformat(timestamp_str)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp_str


def format_event(event):
    """Format a single event for display."""
    formatted = {}
    
    # Format timestamp
    if 'timestamp' in event:
        formatted['timestamp'] = format_timestamp(event['timestamp'])
    
    # Format based on event type
    event_type = event.get('type', 'unknown')
    
    if event_type == 'lifecycle':
        formatted['type'] = 'lifecycle'
        formatted['event'] = event.get('lifecycle_event', 'unknown')
        formatted['agent'] = event.get('agent', 'unknown')
        formatted['workspace'] = event.get('workspace', 'unknown')
        if event.get('metadata'):
            formatted['metadata'] = event['metadata']
    
    elif event_type == 'command':
        formatted['type'] = 'command'
        formatted['command'] = event.get('command', 'unknown')
        formatted['executor'] = event.get('executor', 'unknown')
        if event.get('target'):
            formatted['target'] = event['target']
        if event.get('result'):
            formatted['result'] = event['result']
    
    elif event_type in ['direct', 'queued', 'broadcast', 'task_complete', 'task_start', 'progress_update', 'question']:
        formatted['type'] = event_type
        formatted['from'] = event.get('sender', 'unknown')
        formatted['to'] = event.get('recipient', 'unknown')
        formatted['status'] = event.get('status', 'unknown')
        
        # Truncate message for display
        message = event.get('message', '')
        if len(message) > 100:
            formatted['message'] = message[:97] + '...'
        else:
            formatted['message'] = message
        
        # Add completion summary if available
        if event_type == 'task_complete' and event.get('metadata', {}).get('completion_summary'):
            formatted['summary'] = event['metadata']['completion_summary']
    
    else:
        # Generic formatting for unknown types
        formatted.update(event)
    
    return formatted


@click.command()
@click.option('--agent', '-a', help='Show history for specific agent')
@click.option('--workspace', '-w', help='Show history for specific workspace')
@click.option('--limit', '-l', default=20, help='Number of events to show (default: 20)')
@click.option('--type', '-t', help='Filter by event type (lifecycle, command, direct, queued, task_complete)')
@click.option('--completions', is_flag=True, help='Show only task completion events')
@click.option('--raw', is_flag=True, help='Show raw JSON data')
def history(agent, workspace, limit, type, completions, raw):
    """View agent communication history.
    
    Shows recent communication events between agents, including messages,
    commands, lifecycle events, and task completions.
    
    Examples:
        pylon history                    # Show recent history
        pylon history --agent agent_0_1  # Show history for specific agent
        pylon history --workspace agent_0 # Show history for workspace
        pylon history --completions      # Show task completions
        pylon history --type lifecycle   # Show only lifecycle events
    """
    try:
        # Get appropriate history based on options
        if completions:
            events = communication_history.get_task_completions(limit)
        elif agent:
            events = communication_history.get_agent_history(agent, limit)
        elif workspace:
            events = communication_history.get_workspace_history(workspace, limit)
        else:
            events = communication_history.get_recent_history(limit)
        
        # Filter by type if specified
        if type and not completions:
            events = [e for e in events if e.get('type') == type or e.get('lifecycle_event') == type]
        
        if not events:
            print(json.dumps({
                "status": "success",
                "message": "No history found matching the criteria",
                "data": {
                    "events": [],
                    "count": 0
                }
            }))
            return
        
        # Format output
        if raw:
            # Raw JSON output
            print(json.dumps({
                "status": "success",
                "data": {
                    "events": events,
                    "count": len(events)
                }
            }, indent=2))
        else:
            # Formatted output
            formatted_events = [format_event(e) for e in events]
            print(json.dumps({
                "status": "success",
                "message": f"Found {len(events)} event(s)",
                "data": {
                    "events": formatted_events,
                    "count": len(events)
                }
            }, indent=2))
    
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to retrieve history: {str(e)}"
        }))
        sys.exit(1)


@click.command()
def clear_history():
    """Clear all communication history.
    
    This will delete all recorded communication events from the history file.
    Use with caution as this action cannot be undone.
    """
    try:
        communication_history.clear_history()
        print(json.dumps({
            "status": "success",
            "message": "Communication history cleared successfully"
        }))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to clear history: {str(e)}"
        }))
        sys.exit(1)