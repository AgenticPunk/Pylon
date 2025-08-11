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
from pylon.utils.agent_directory import AgentDirectoryManager
from pathlib import Path

async def close_by_alias(connection, alias):
    """Async function to close a workspace, window, or agent by alias."""
    # Sync database before closing
    await sync_before_command(connection)
    
    manager = ITermManager()
    db = DatabaseManager()
    
    # First check if it's a workspace
    workspace_info = db.get_workspace_info(alias) if hasattr(db, 'get_workspace_info') else None
    if workspace_info:
        # Closing entire workspace - close all windows and agents
        workspace_id = workspace_info['workspace_id']
        
        # Get all windows in workspace
        windows = db.get_workspace_windows(workspace_id) if hasattr(db, 'get_workspace_windows') else []
        
        closed_items = {'windows': [], 'agents': []}
        agent_dir_manager = AgentDirectoryManager()
        
        for window in windows:
            # Get panes for this window
            panes = db.get_panes_by_window(window['alias'])
            
            # Close all panes
            for pane in panes:
                try:
                    await manager.close_pane(connection, pane['pane_id'])
                    db.mark_pane_closed(pane['alias'])
                    closed_items['agents'].append(pane['alias'])
                    
                    # Archive agent directory if it exists
                    if pane.get('agent_id'):
                        archived_path = agent_dir_manager.archive_agent_directory(pane['agent_id'])
                        if archived_path:
                            agent_dir_manager.write_agent_log(
                                pane['agent_id'],
                                f"Agent closed as part of workspace closure, archived to {archived_path}",
                                "info"
                            )
                    
                    # Record closure
                    communication_history.record_agent_lifecycle(
                        agent_name=pane['alias'],
                        event_type='closed',
                        workspace=alias,
                        metadata={'closed_by': 'user', 'part_of_workspace_close': True}
                    )
                except:
                    pass  # Pane might already be closed
            
            # Mark window closed
            db.mark_window_closed(window['window_id'])
            closed_items['windows'].append(window['alias'])
        
        # Mark workspace as closed
        if hasattr(db, 'mark_workspace_closed'):
            db.mark_workspace_closed(workspace_id)
        
        return {
            "type": "workspace",
            "alias": alias,
            "workspace_id": workspace_id,
            "closed_windows": closed_items['windows'],
            "closed_agents": closed_items['agents']
        }
    
    # Check if it's an orchestrator (ends with _0)
    if alias.endswith('_0'):
        # This is an orchestrator - check if workspace has other agents
        workspace_name = alias[:-2]  # Remove '_0'
        workspace_info = db.get_workspace_info(workspace_name) if hasattr(db, 'get_workspace_info') else None
        
        if workspace_info:
            # Count agents in workspace
            agents = db.get_workspace_agents(workspace_info['workspace_id']) if hasattr(db, 'get_workspace_agents') else []
            if len(agents) > 1:
                # Workspace has other agents - warn user
                raise ValueError(f"Cannot close orchestrator {alias} while workspace has {len(agents)-1} other agent(s). Close the entire workspace '{workspace_name}' or individual agents first.")
    
    # Check if it's a direct pane alias
    pane_info = db.get_pane_by_alias(alias)
    if pane_info:
        # It's a pane alias
        result = await manager.close_pane(connection, pane_info['pane_id'])
        db.mark_pane_closed(alias)
        
        # Archive agent directory if it exists
        if pane_info.get('agent_id'):
            agent_dir_manager = AgentDirectoryManager()
            archived_path = agent_dir_manager.archive_agent_directory(pane_info['agent_id'])
            if archived_path:
                # Log the archival
                agent_dir_manager.write_agent_log(
                    pane_info['agent_id'], 
                    f"Agent closed and directory archived to {archived_path}",
                    "info"
                )
        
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
    """Close agents, windows, or entire workspaces.
    
    The close command understands the workspace hierarchy:
    - Close an entire workspace: All windows and agents within it
    - Close a window: All agents within that window
    - Close specific agents: Individual panes
    
    Examples:
    - pylon close my_project       # Close entire workspace
    - pylon close my_project_0     # Close orchestrator (warns if workspace has other agents)
    - pylon close my_project_3     # Close specific agent
    - pylon close my_project_window_1  # Close specific window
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