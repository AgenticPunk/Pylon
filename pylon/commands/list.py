"""List command for showing active sessions."""

import click
import json
import sys
from pylon.utils.db_manager import DatabaseManager

@click.command()
@click.option('--json', 'json_output', is_flag=True, help='Output in JSON format')
@click.option('--workspace', '-w', help='Filter by specific workspace')
def list(json_output, workspace):
    """List all active workspaces and their agents in hierarchical view.
    
    Shows the workspace > window > pane hierarchy:
    - Workspaces contain all project work
    - Windows group related agents
    - Panes host individual agents
    - Orchestrator (position 0) manages the entire workspace
    """
    # Sync is now automatic before every command
    db = DatabaseManager()
    
    # Run async sync
    async def sync_and_list(connection):
        from pylon.utils.sync import sync_before_command
        await sync_before_command(connection)
    
    import iterm2
    iterm2.run_until_complete(sync_and_list)
    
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
            
            print(f"\n🏢 Active Workspaces ({len(workspaces)})\n" + "="*50)
            
            for ws in workspaces:
                ws_name = ws.get('workspace', ws.get('workspace_name', 'Unknown'))
                ws_id = ws.get('workspace_id', 'N/A')
                
                print(f"\n📦 WORKSPACE: {ws_name}")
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
                    print(f"\n   📂 Window: {window_name}")
                    print(f"      Agents ({len(agents)}):")
                    
                    for agent in agents:
                        role_icon = "👑" if agent['role'] == 'orchestrator' else "🤖"
                        watch_indicator = " 👁️" if agent.get('watch') else ""
                        print(f"      {role_icon} {agent['name']}{watch_indicator}")
                        print(f"         └─ {agent['command']}")
            
            print("\n" + "="*50)
            print("\n💡 Tips:")
            print("  - Use 'pylon add <workspace>' to add agents")
            print("  - Use 'pylon send-prompt <agent> <message>' to communicate")
            print("  - Use 'pylon close <agent>' to close specific agents")
            print("  - Orchestrator (👑) manages the entire workspace")
            print("  - Watch mode (👁️) indicates auto-continuation is enabled")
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
            import traceback
            print(f"Debug info: {traceback.format_exc()}")
        sys.exit(1)