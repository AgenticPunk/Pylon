"""Session monitoring system for orchestrator awareness."""

import time
import json
from typing import Dict, Optional, List
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.message_queue import message_queue


class SessionMonitor:
    """Monitors session activity and coordinates with message queue."""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.session_states = {}  # {session_id: 'idle'|'busy'}
        self.last_activity = {}  # {session_id: timestamp}
        self.workspace_sessions = {}  # {workspace: [session_ids]}
        self.orchestrator_callbacks = {}  # {workspace: callback_function}
        
    def is_orchestrator(self, session_id: str) -> bool:
        """Check if a session is an orchestrator (index 0)."""
        return session_id.endswith('_0')
    
    def get_workspace_from_session(self, session_id: str) -> Optional[str]:
        """Extract workspace name from session ID."""
        # Extract workspace from session_id (e.g., 'agent_2_1' -> 'agent_2')
        parts = session_id.rsplit('_', 1)
        if len(parts) == 2:
            return parts[0]
        return None
    
    def get_workspace_orchestrator(self, session_id: str) -> Optional[str]:
        """Get the orchestrator session ID for a given session's workspace."""
        workspace = self.get_workspace_from_session(session_id)
        if workspace:
            return f"{workspace}_0"
        return None
    
    def update_session_state(self, session_id: str, state: str) -> Optional[str]:
        """Update a session's state and notify orchestrator if needed.
        
        Args:
            session_id: Session to update
            state: New state ('idle' or 'busy')
            
        Returns:
            Notification message for orchestrator if applicable
        """
        old_state = self.session_states.get(session_id, 'idle')
        self.session_states[session_id] = state
        self.last_activity[session_id] = time.time()
        
        # Update message queue state
        message_queue.set_session_state(session_id, state)
        
        # Check if this state change affects workspace completion
        if old_state == 'busy' and state == 'idle':
            self._check_workspace_completion(session_id)
                
        return None
    
    def _check_workspace_completion(self, session_id: str):
        """Check if all agents in a workspace are idle and notify orchestrator."""
        workspace = self.get_workspace_from_session(session_id)
        if not workspace:
            return
        
        orchestrator = f"{workspace}_0"
        
        # Don't notify if the orchestrator itself went idle
        if session_id == orchestrator:
            return
        
        # Get all sessions in this workspace
        workspace_agents = []
        sessions = self.db.get_active_sessions()
        for session in sessions:
            if session['alias'] == workspace:
                for pane in session['panes']:
                    if not pane['alias'].endswith('_0'):  # Skip orchestrator
                        workspace_agents.append(pane['alias'])
        
        # Check if all non-orchestrator agents are idle
        all_idle = True
        idle_agents = []
        for agent in workspace_agents:
            agent_state = self.session_states.get(agent, 'idle')
            if agent_state == 'busy':
                all_idle = False
                break
            else:
                idle_agents.append(agent)
        
        # If all agents are idle, notify orchestrator
        if all_idle and workspace_agents:
            notification = f"""[WORKSPACE ACTIVITY UPDATE]
All specialist agents in workspace '{workspace}' are now idle.

Idle agents: {', '.join(idle_agents)}

Suggested actions:
1. Review PYLON.md for project status
2. Check if all tasks are complete
3. Consider next steps:
   - Assign new tasks to agents
   - Create new specialist agents  
   - Spawn a reviewer agent
   - Mark project complete

Use 'pylon list' to see detailed status."""
            
            # Queue notification with high priority
            message_queue.queue_message(
                orchestrator,
                notification,
                sender='session_monitor',
                priority=10,
                metadata={'type': 'workspace_idle', 'workspace': workspace}
            )
    
    def _create_notification(self, orchestrator_id: str, session_id: str, event: str) -> str:
        """Create notification message for orchestrator about session events."""
        notification = {
            'type': 'session_event',
            'session': session_id,
            'event': event,
            'timestamp': time.time(),
            'queued_messages': message_queue.get_queue_size(session_id)
        }
        
        # Queue notification for orchestrator
        message_queue.queue_message(
            orchestrator_id,
            json.dumps(notification, indent=2),
            sender='session_monitor',
            priority=5  # Medium priority for system notifications
        )
        
        return json.dumps(notification)
    
    def register_workspace(self, workspace: str, session_ids: List[str]):
        """Register all sessions in a workspace for monitoring."""
        self.workspace_sessions[workspace] = session_ids
        
        # Initialize states for all sessions
        for session_id in session_ids:
            if session_id not in self.session_states:
                self.session_states[session_id] = 'idle'
                self.last_activity[session_id] = time.time()
    
    def get_session_status(self, session_id: str) -> Dict:
        """Get current status of a session."""
        return {
            'state': self.session_states.get(session_id, 'idle'),
            'last_activity': self.last_activity.get(session_id, 0),
            'time_in_state': time.time() - self.last_activity.get(session_id, time.time()),
            'is_orchestrator': self.is_orchestrator(session_id),
            'workspace': self.get_workspace_from_session(session_id),
            'queued_messages': message_queue.get_queue_size(session_id)
        }
    
    def get_workspace_status(self, workspace: str) -> Dict:
        """Get status of all sessions in a workspace."""
        sessions = self.db.get_active_sessions()
        workspace_status = {
            'workspace': workspace,
            'orchestrator': f"{workspace}_0",
            'sessions': {}
        }
        
        for session in sessions:
            if session['alias'] == workspace:
                for pane in session['panes']:
                    pane_id = pane['alias']
                    workspace_status['sessions'][pane_id] = self.get_session_status(pane_id)
                    
        # Add summary statistics
        total_sessions = len(workspace_status['sessions'])
        busy_sessions = sum(1 for s in workspace_status['sessions'].values() if s['state'] == 'busy')
        idle_sessions = total_sessions - busy_sessions
        
        workspace_status['summary'] = {
            'total': total_sessions,
            'busy': busy_sessions,
            'idle': idle_sessions,
            'total_queued_messages': sum(s['queued_messages'] for s in workspace_status['sessions'].values())
        }
        
        return workspace_status
    
    def mark_completion(self, session_id: str, summary: str):
        """Mark a session as having completed its task.
        
        Args:
            session_id: Session that completed
            summary: Summary of what was completed
        """
        # Update state to idle
        self.update_session_state(session_id, 'idle')
        
        # Send completion notification to orchestrator
        orchestrator = self.get_workspace_orchestrator(session_id)
        if orchestrator and orchestrator != session_id:
            completion_msg = f"TASK_COMPLETE from {session_id}: {summary}"
            message_queue.queue_message(
                orchestrator,
                completion_msg,
                sender=session_id,
                priority=10,  # High priority for completions
                metadata={'type': 'completion', 'session': session_id}
            )
    
    def get_idle_sessions(self, workspace: Optional[str] = None) -> List[str]:
        """Get list of idle sessions, optionally filtered by workspace."""
        idle_sessions = []
        for session_id, state in self.session_states.items():
            if state == 'idle':
                if workspace is None or self.get_workspace_from_session(session_id) == workspace:
                    idle_sessions.append(session_id)
        return idle_sessions
    
    def get_busy_sessions(self, workspace: Optional[str] = None) -> List[str]:
        """Get list of busy sessions, optionally filtered by workspace."""
        busy_sessions = []
        for session_id, state in self.session_states.items():
            if state == 'busy':
                if workspace is None or self.get_workspace_from_session(session_id) == workspace:
                    busy_sessions.append(session_id)
        return busy_sessions


# Global session monitor instance
session_monitor = SessionMonitor()