"""Workspace monitoring command for automatic orchestrator notification."""

import click
import json
import sys
import asyncio
import time
import iterm2
from typing import Dict, Set, Optional
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.session_monitor import session_monitor
from pylon.utils.message_queue import message_queue


class WorkspaceActivityMonitor:
    """Monitors workspace agent activity and notifies orchestrator when all stop."""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.active_workspaces = {}  # {workspace_name: {sessions: set, last_check: time}}
        self.notified_workspaces = set()  # Track which workspaces we've notified
        
    def get_workspace_agents(self, workspace_name: str) -> Dict:
        """Get all agents in a workspace with their status."""
        sessions = self.db.get_active_sessions()
        agents = {}
        
        for session in sessions:
            if session['alias'] == workspace_name:
                for pane in session['panes']:
                    agent_name = pane['alias']
                    # Get activity status from database
                    agents[agent_name] = {
                        'pane_id': pane['pane_id'],
                        'command': pane.get('command', ''),
                        'is_orchestrator': agent_name.endswith('_0'),
                        'state': session_monitor.session_states.get(agent_name, 'unknown')
                    }
        
        return agents
    
    def check_workspace_activity(self, workspace_name: str) -> Dict:
        """Check if all non-orchestrator agents in a workspace are stopped."""
        agents = self.get_workspace_agents(workspace_name)
        
        if not agents:
            return {
                'workspace': workspace_name,
                'orchestrator': None,
                'total_specialists': 0,
                'active_specialists': [],
                'idle_specialists': [],
                'all_stopped': False,
                'agents': {},
                'reason': 'no_agents'
            }
        
        # Separate orchestrator from specialists
        orchestrator = None
        specialists = []
        
        for agent_name, info in agents.items():
            if info['is_orchestrator']:
                orchestrator = agent_name
            else:
                specialists.append(agent_name)
        
        # Check if all specialists are idle or closed
        active_specialists = []
        idle_specialists = []
        
        for specialist in specialists:
            state = agents[specialist]['state']
            if state == 'busy' or state == 'unknown':
                active_specialists.append(specialist)
            else:
                idle_specialists.append(specialist)
        
        return {
            'workspace': workspace_name,
            'orchestrator': orchestrator,
            'total_specialists': len(specialists),
            'active_specialists': active_specialists,
            'idle_specialists': idle_specialists,
            'all_stopped': len(active_specialists) == 0 and len(specialists) > 0,
            'agents': agents
        }
    
    async def monitor_workspace(self, workspace_name: str, interval: int = 5):
        """Continuously monitor a workspace and notify orchestrator when all agents stop."""
        print(f"Starting workspace monitor for {workspace_name}")
        print(f"Checking every {interval} seconds for idle agents...")
        
        while True:
            try:
                status = self.check_workspace_activity(workspace_name)
                
                # Check if all specialists have stopped
                if status['all_stopped'] and workspace_name not in self.notified_workspaces:
                    # All specialists are idle, notify orchestrator
                    orchestrator = status['orchestrator']
                    if orchestrator:
                        # Send notification to orchestrator
                        notification = f"""[WORKSPACE STATUS NOTIFICATION]
All specialist agents in workspace '{workspace_name}' have stopped or are idle.

Status Summary:
- Total specialists: {status['total_specialists']}
- Idle specialists: {len(status['idle_specialists'])}
- Active specialists: {len(status['active_specialists'])}

Idle agents: {', '.join(status['idle_specialists']) if status['idle_specialists'] else 'none'}

Action Required:
1. Review the PYLON.md file for project status
2. Check if all tasks are complete
3. Decide whether to:
   - Assign new tasks to existing agents
   - Create new specialist agents
   - Spawn a reviewer agent to assess progress
   - Mark the project as complete

Use 'pylon list' to see all agents and their status."""
                        
                        # Queue the notification with high priority
                        message_queue.queue_message(
                            orchestrator,
                            notification,
                            sender='workspace_monitor',
                            priority=10  # High priority
                        )
                        
                        # Mark workspace as notified
                        self.notified_workspaces.add(workspace_name)
                        
                        print(f"\n✓ Notified orchestrator {orchestrator} that all agents are idle")
                        print(f"  Idle agents: {', '.join(status['idle_specialists'])}")
                        
                elif not status['all_stopped'] and workspace_name in self.notified_workspaces:
                    # Agents became active again, reset notification
                    self.notified_workspaces.remove(workspace_name)
                    print(f"\n✓ Workspace {workspace_name} is active again")
                    print(f"  Active agents: {', '.join(status['active_specialists'])}")
                
                # Print current status
                if status['active_specialists']:
                    print(f".", end="", flush=True)  # Show we're still monitoring
                
            except Exception as e:
                print(f"\nError monitoring workspace: {e}")
            
            await asyncio.sleep(interval)
    
    async def monitor_all_workspaces(self, interval: int = 5):
        """Monitor all active workspaces for agent activity."""
        print("Starting global workspace monitor...")
        print(f"Checking all workspaces every {interval} seconds")
        
        while True:
            try:
                sessions = self.db.get_active_sessions()
                workspaces = set()
                
                # Collect all unique workspace names
                for session in sessions:
                    workspace_name = session['alias']
                    if workspace_name:
                        workspaces.add(workspace_name)
                
                # Check each workspace
                for workspace_name in workspaces:
                    status = self.check_workspace_activity(workspace_name)
                    
                    # Notify if all stopped
                    if status['all_stopped'] and workspace_name not in self.notified_workspaces:
                        orchestrator = status['orchestrator']
                        if orchestrator:
                            notification = f"""[WORKSPACE STATUS NOTIFICATION]
All specialist agents in workspace '{workspace_name}' have stopped or are idle.

Status Summary:
- Total specialists: {status['total_specialists']}
- Idle specialists: {len(status['idle_specialists'])}

Idle agents: {', '.join(status['idle_specialists']) if status['idle_specialists'] else 'none'}

Action Required:
1. Review the PYLON.md file for project status
2. Check if all tasks are complete
3. Decide next steps (new tasks, review, or completion)

Use 'pylon list' to see all agents and their status."""
                            
                            message_queue.queue_message(
                                orchestrator,
                                notification,
                                sender='workspace_monitor',
                                priority=10
                            )
                            
                            self.notified_workspaces.add(workspace_name)
                            print(f"\n✓ Notified {orchestrator} about idle agents in {workspace_name}")
                    
                    elif not status['all_stopped'] and workspace_name in self.notified_workspaces:
                        self.notified_workspaces.remove(workspace_name)
                        print(f"\n✓ Workspace {workspace_name} is active again")
                
            except Exception as e:
                print(f"\nError in global monitor: {e}")
            
            await asyncio.sleep(interval)


@click.group()
def workspace_monitor():
    """Monitor workspace agent activity and notify orchestrator."""
    pass


@workspace_monitor.command(name='start')
@click.argument('workspace')
@click.option('--interval', type=int, default=5, help='Check interval in seconds')
@click.option('--global', 'global_monitor', is_flag=True, help='Monitor all workspaces')
def start_monitor(workspace, interval, global_monitor):
    """Start monitoring a workspace for agent activity.
    
    Automatically notifies the orchestrator when all specialist agents
    in the workspace have stopped or are idle.
    """
    monitor = WorkspaceActivityMonitor()
    
    async def run(connection):
        await sync_before_command(connection)
        
        if global_monitor:
            await monitor.monitor_all_workspaces(interval)
        else:
            await monitor.monitor_workspace(workspace, interval)
    
    try:
        iterm2.run_until_complete(run)
    except KeyboardInterrupt:
        print("\n\nMonitor stopped by user")
        sys.exit(0)
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)


@workspace_monitor.command(name='status')
@click.argument('workspace')
def check_status(workspace):
    """Check current status of agents in a workspace."""
    monitor = WorkspaceActivityMonitor()
    
    try:
        status = monitor.check_workspace_activity(workspace)
        
        # Format output
        output = {
            'workspace': workspace,
            'orchestrator': status['orchestrator'],
            'specialists': {
                'total': status['total_specialists'],
                'active': status['active_specialists'],
                'idle': status['idle_specialists']
            },
            'all_stopped': status['all_stopped'],
            'agents_detail': {}
        }
        
        # Add agent details
        for agent_name, info in status['agents'].items():
            output['agents_detail'][agent_name] = {
                'is_orchestrator': info['is_orchestrator'],
                'state': info['state'],
                'command': info['command'][:50] + '...' if len(info['command']) > 50 else info['command']
            }
        
        print(json.dumps(output, indent=2))
        
        if status['all_stopped']:
            print("\n⚠️  All specialist agents are idle!")
            print("The orchestrator should review PYLON.md and decide next steps.")
        
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)


@workspace_monitor.command(name='notify-orchestrator')
@click.argument('workspace')
@click.option('--message', help='Custom message to send to orchestrator')
def notify_orchestrator(workspace, message):
    """Manually notify the orchestrator of a workspace."""
    
    async def run(connection):
        await sync_before_command(connection)
        
        db = DatabaseManager()
        orchestrator = f"{workspace}_0"
        
        # Default message if not provided
        if not message:
            message = f"""[MANUAL NOTIFICATION]
This is a manual notification for workspace '{workspace}'.

Please review:
1. Current agent status with 'pylon list'
2. Project progress in PYLON.md
3. Any pending tasks or issues

Consider next steps for the project."""
        
        # Send notification
        from pylon.commands.send_prompt import send_prompt_to_session
        
        result = await send_prompt_to_session(
            connection,
            orchestrator,
            message,
            no_enter=False,
            force=True,
            sender='workspace_monitor'
        )
        
        return result
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        
        print(json.dumps({
            'status': 'success',
            'message': f'Notified orchestrator {workspace}_0',
            'result': result
        }))
        
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)