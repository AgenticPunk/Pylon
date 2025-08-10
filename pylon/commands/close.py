"""Close command for terminating iTerm2 panes and windows."""

import click
import iterm2
import json
import sys
from pylon.utils.iterm_manager import ITermManager
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.communication_history import communication_history
from pylon.utils.team_roster import TeamRoster
from pathlib import Path

async def close_by_alias(connection, alias):
    """Async function to close a pane or window by alias."""
    # Sync database before closing
    await sync_before_command(connection)
    
    manager = ITermManager()
    db = DatabaseManager()
    
    # First check if it's a direct pane alias
    pane_info = db.get_pane_by_alias(alias)
    if pane_info:
        # It's a pane alias
        result = await manager.close_pane(connection, pane_info['pane_id'])
        db.mark_pane_closed(alias)
        
        # Record agent closure in history
        # Find the workspace this pane belongs to
        workspace = None
        sessions = db.get_active_sessions()
        for session in sessions:
            for pane in session.get('panes', []):
                if pane['alias'] == alias:
                    workspace = session['alias']
                    break
            if workspace:
                break
        
        communication_history.record_agent_lifecycle(
            agent_name=alias,
            event_type='closed',
            workspace=workspace or 'unknown',
            metadata={'closed_by': 'user'}
        )
        
        # Update team roster for single pane
        try:
            roster = TeamRoster()
            roster.close_agent(alias, reason="Closed by user")
        except:
            pass  # Roster might not exist
        
        return {"type": "pane", "alias": alias, **result}
    
    # Then check if it's a window alias
    window_info = db.get_window_by_alias(alias)
    if window_info:
        # It's a window alias - close all panes in the window
        
        # Get all panes for this window
        sessions = db.get_active_sessions()
        window_panes = []
        for session in sessions:
            if session['alias'] == alias:
                window_panes = session['panes']
                break
        
        # Close all panes in the window
        closed_panes = []
        for pane in window_panes:
            try:
                await manager.close_pane(connection, pane['pane_id'])
                closed_panes.append(pane['alias'])
                
                # Record each pane closure
                communication_history.record_agent_lifecycle(
                    agent_name=pane['alias'],
                    event_type='closed',
                    workspace=alias,
                    metadata={'closed_by': 'user', 'part_of_window_close': True}
                )
                
                # Update team roster
                try:
                    roster = TeamRoster()
                    roster.close_agent(pane['alias'], reason="Window closed by user")
                except:
                    pass  # Roster might not exist
            except:
                pass  # Pane might already be closed
        
        db.mark_window_closed(window_info['window_id'])
        return {
            "type": "window", 
            "alias": alias, 
            "closed_panes": closed_panes
        }
    
    # If not found directly, try to parse as window_pane format
    # This handles both underscore notations: "window_pane" for auto aliases 
    # and "windowalias_panealias" for custom aliases
    if '_' in alias:
        # Find the last underscore to split window and pane parts
        # This handles cases like "dev_team_alice" or "agent_0_1"
        parts = alias.rsplit('_', 1)
        if len(parts) == 2:
            window_part, pane_part = parts
            
            # Try to find the pane by reconstructing possible aliases
            # First try the exact alias
            pane_info = db.get_pane_by_alias(alias)
            if pane_info:
                result = await manager.close_pane(connection, pane_info['pane_id'])
                db.mark_pane_closed(alias)
                return {"type": "pane", "alias": alias, **result}
            
            # If not found, it might be a window_index format
            # Try to find window and then construct pane alias
            window_info = db.get_window_by_alias(window_part)
            if window_info:
                # Try both the custom alias and indexed alias
                possible_aliases = [alias, f"{window_part}_{pane_part}"]
                for pane_alias in possible_aliases:
                    pane_info = db.get_pane_by_alias(pane_alias)
                    if pane_info:
                        result = await manager.close_pane(connection, pane_info['pane_id'])
                        db.mark_pane_closed(pane_alias)
                        return {"type": "pane", "alias": pane_alias, **result}
    
    raise ValueError(f"No active window or pane found with alias: {alias}")

@click.command()
@click.argument('aliases', nargs=-1, required=True)
def close(aliases):
    """Close iTerm2 panes or windows by their aliases.
    
    Examples:
    - pylon close agent_0          # Close entire window
    - pylon close agent_0_1        # Close specific pane
    - pylon close agent_0 agent_1  # Close multiple windows
    - pylon close frontend backend # Close multiple custom-named panes
    """
    # Convert tuple to list for easier handling
    alias_list = list(aliases)
    
    # Output initial status
    print(json.dumps({
        "status": "starting", 
        "message": f"Closing {len(alias_list)} item(s): {', '.join(alias_list)}"
    }))
    sys.stdout.flush()
    
    results = []
    errors = []
    
    async def run(connection):
        nonlocal results, errors
        for alias in alias_list:
            try:
                result = await close_by_alias(connection, alias)
                results.append({
                    "alias": alias,
                    "status": "success",
                    "details": result
                })
            except ValueError as e:
                errors.append({
                    "alias": alias,
                    "status": "error",
                    "message": str(e)
                })
            except Exception as e:
                errors.append({
                    "alias": alias,
                    "status": "error",
                    "message": f"Failed to close: {str(e)}"
                })
    
    try:
        iterm2.run_until_complete(run)
        
        # Output results
        if errors:
            print(json.dumps({
                "status": "partial" if results else "error",
                "message": f"Closed {len(results)} item(s), failed {len(errors)} item(s)",
                "data": {
                    "success": results,
                    "errors": errors
                }
            }))
            sys.exit(1 if not results else 0)
        else:
            print(json.dumps({
                "status": "success",
                "message": f"Successfully closed {len(results)} item(s)",
                "data": results
            }))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Fatal error: {str(e)}"
        }))
        sys.exit(1)