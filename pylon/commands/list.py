"""List command for showing active sessions."""

import click
import json
import sys
from pylon.utils.db_manager import DatabaseManager

@click.command(name='list')
@click.option('--json', 'json_output', is_flag=True, help='Output in JSON format')
@click.option('--workspace', '-w', help='Filter by specific workspace')
def list_command(json_output, workspace):
    """List all active workspaces and their agents in hierarchical view.
    
    Shows the workspace > window > pane hierarchy:
    - Workspaces contain all project work
    - Windows group related agents
    - Panes host individual agents
    - Orchestrator (position 0) manages the entire workspace
    """
    # Initialize database
    db = DatabaseManager()
    
    # Skip iTerm2 sync on Python 3.13 due to compatibility issues
    import sys
    if sys.version_info[:2] != (3, 13):
        # Run async sync for other Python versions
        async def sync_and_list(connection):
            from pylon.utils.sync import sync_before_command
            await sync_before_command(connection)
        
        import iterm2
        try:
            iterm2.run_until_complete(sync_and_list)
        except Exception as e:
            # Handle connection errors gracefully
            error_str = str(e) if e else "Unknown error"
            if "recursion" not in error_str.lower() and "buffer" not in error_str.lower():
                print(f"Warning: Could not sync with iTerm2: {error_str}")
    
    # Clean up empty workspaces
    db.cleanup_empty_workspaces()
    
    try:
        # Get all active workspaces
        workspaces = db.get_active_workspaces() if hasattr(db, 'get_active_workspaces') else []
        
        # If no workspaces table yet, fall back to window-based view
        if not workspaces:
            # Try to infer workspaces from windows
            sessions = db.get_active_sessions()
            workspace_data = {}
            
            for session in sessions:
                # Infer workspace name from window alias
                ws_name = session['alias']
                if '_window_' in ws_name:
                    ws_name = ws_name.split('_window_')[0]
                
                if workspace and workspace != ws_name:
                    continue
                
                if ws_name not in workspace_data:
                    workspace_data[ws_name] = {
                        'workspace': ws_name,
                        'workspace_id': 'legacy',
                        'windows': {}
                    }
                
                workspace_data[ws_name]['windows'][session['alias']] = {
                    'window': session['alias'],
                    'window_id': session['window_id'],
                    'agents': []
                }
                
                for pane in session['panes']:
                    agent_info = {
                        'name': pane['alias'],
                        'role': 'orchestrator' if pane['alias'].endswith('_0') else 'agent',
                        'pane_id': pane['pane_id'],
                        'command': pane['command'][:50] + '...' if len(pane['command']) > 50 else pane['command'],
                        'pwd': pane['pwd'],
                        'watch': bool(pane.get('watch_enabled', False))
                    }
                    workspace_data[ws_name]['windows'][session['alias']]['agents'].append(agent_info)
            
            workspaces = list(workspace_data.values())
        
        # Format output
        if json_output:
            # JSON output
            print(json.dumps({
                "status": "success",
                "message": f"Found {len(workspaces)} active workspace(s)",
                "data": workspaces
            }, indent=2))
        else:
            # Human-readable hierarchical output
            if not workspaces:
                print("No active workspaces found.")
                return
            
            print(f"\nActive Workspaces ({len(workspaces)})\n" + "="*50)
            
            for ws in workspaces:
                ws_name = ws.get('workspace', ws.get('workspace_name', 'Unknown'))
                ws_id = ws.get('workspace_id', 'N/A')
                
                print(f"\nWORKSPACE: {ws_name}")
                print(f"   ID: {ws_id}")
                
                # Count total agents
                total_agents = 0
                orchestrator = None
                
                for window_name, window_data in ws.get('windows', {}).items():
                    agents = window_data.get('agents', [])
                    total_agents += len(agents)
                    
                    # Find orchestrator
                    for agent in agents:
                        if agent['role'] == 'orchestrator':
                            orchestrator = agent['name']
                
                print(f"   Orchestrator: {orchestrator or 'None'}")
                print(f"   Total Agents: {total_agents}")
                
                # Show windows and agents
                for window_name, window_data in ws.get('windows', {}).items():
                    agents = window_data.get('agents', [])
                    print(f"\n   Window: {window_name}")
                    print(f"      Agents ({len(agents)}):")
                    
                    for agent in agents:
                        role_icon = "[O]" if agent['role'] == 'orchestrator' else "[A]"
                        watch_indicator = " [W]" if agent.get('watch') else ""
                        
                        # Get human alias if available
                        db = DatabaseManager()
                        pane_info = db.get_pane_by_alias(agent['name'])
                        human_alias = pane_info.get('human_alias', '') if pane_info else ''
                        role_desc = pane_info.get('role_description', '') if pane_info else ''
                        
                        # Display with unified format: human-alias(agent-id)
                        if human_alias:
                            # Unified format for addressing
                            address = f"{human_alias}({agent['name']})"
                            print(f"      {role_icon} {address}{watch_indicator}")
                            if role_desc:
                                print(f"         ├─ Role: {role_desc}")
                            print(f"         ├─ Address: {address}")
                            print(f"         └─ Command: {agent['command']}")
                        else:
                            # Fallback if no human alias
                            print(f"      {role_icon} {agent['name']}{watch_indicator}")
                            print(f"         ├─ Address: {agent['name']}")
                            print(f"         └─ Command: {agent['command']}")
            
            print("\n" + "="*50)
            print("\nAddressing Format: human-alias(agent-id)")
            print("  Example: orchestrator(workspace_1_0)")
            print("  Example: backend-developer(workspace_1_1)")
            print("\nTips:")
            print("  - Use 'pylon send-prompt <address> <message>' to communicate")
            print("  - Address format: human-alias(agent-id) or just alias")
            print("  - Use 'pylon list' to see all agent addresses")
            print("  - Orchestrator [O] manages the entire workspace")
            print("  - Watch mode [W] indicates auto-continuation is enabled")
            print()
        
    except Exception as e:
        # Only output JSON error if not in human-readable mode
        if json_output:
            print(json.dumps({
                "status": "error",
                "message": f"Failed to list sessions: {str(e)}"
            }))
        else:
            print(f"\nError: {str(e)}")
        sys.exit(1)