"""Communication history manager for recording agent interactions."""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional, List


class CommunicationHistory:
    """Manages recording and retrieval of agent communication history."""
    
    def __init__(self):
        """Initialize the communication history manager."""
        self.history_file = self._get_history_file_path()
        self._ensure_history_file_exists()
    
    def _get_history_file_path(self) -> Path:
        """Get the path to the communication history file.
        
        Returns:
            Path to the history.jsonl file in .pylon directory
        """
        # Get current working directory
        cwd = Path.cwd()
        
        # .pylon directory should already exist (created by pylon create/add commands)
        pylon_dir = cwd / '.pylon'
        
        # Return path to history file
        return pylon_dir / 'communication_history.jsonl'
    
    def _ensure_history_file_exists(self):
        """Ensure the history file exists, create if necessary."""
        # Only create file if parent directory exists
        # Parent directory (.pylon) is created by pylon create/add commands
        if self.history_file.parent.exists() and not self.history_file.exists():
            self.history_file.touch()
    
    def record_message(self, 
                      sender: str,
                      recipient: str, 
                      message: str,
                      message_type: str = 'direct',
                      status: str = 'sent',
                      metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Record a communication event to the history file.
        
        Args:
            sender: The sender of the message (agent name or 'user')
            recipient: The recipient of the message (agent name or window alias)
            message: The message content
            message_type: Type of message ('direct', 'queued', 'broadcast', 'task_complete')
            status: Status of the message ('sent', 'queued', 'delivered', 'failed')
            metadata: Additional metadata about the message
            
        Returns:
            The recorded event dictionary
        """
        event = {
            'timestamp': datetime.now().isoformat(),
            'sender': sender,
            'recipient': recipient,
            'message': message,
            'type': message_type,
            'status': status,
            'metadata': metadata or {}
        }
        
        # Detect special message types
        if 'TASK_COMPLETE:' in message:
            event['type'] = 'task_complete'
            # Extract task completion summary
            summary_start = message.find('TASK_COMPLETE:') + len('TASK_COMPLETE:')
            event['metadata']['completion_summary'] = message[summary_start:].strip()
        elif message.startswith('Starting:') or message.startswith('Starting work on'):
            event['type'] = 'task_start'
        elif message.startswith('Progress:'):
            event['type'] = 'progress_update'
        elif message.startswith('Question:'):
            event['type'] = 'question'
        
        # Write to JSONL file (only if directory exists)
        try:
            if self.history_file.parent.exists():
                self._ensure_history_file_exists()
                with open(self.history_file, 'a') as f:
                    f.write(json.dumps(event) + '\n')
        except Exception as e:
            # Silently skip if .pylon directory doesn't exist
            pass
        
        return event
    
    def record_command(self,
                      command: str,
                      executor: str,
                      target: Optional[str] = None,
                      result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Record a Pylon command execution.
        
        Args:
            command: The Pylon command executed
            executor: Who executed the command
            target: Target of the command (if applicable)
            result: Result of the command execution
            
        Returns:
            The recorded event dictionary
        """
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': 'command',
            'command': command,
            'executor': executor,
            'target': target,
            'result': result or {}
        }
        
        # Write to JSONL file (only if directory exists)
        try:
            if self.history_file.parent.exists():
                self._ensure_history_file_exists()
                with open(self.history_file, 'a') as f:
                    f.write(json.dumps(event) + '\n')
        except Exception as e:
            # Silently skip if .pylon directory doesn't exist
            pass
        
        return event
    
    def record_agent_lifecycle(self,
                              agent_name: str,
                              event_type: str,
                              workspace: str,
                              metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Record agent lifecycle events (creation, closure, etc).
        
        Args:
            agent_name: Name of the agent
            event_type: Type of lifecycle event ('created', 'closed', 'paused', 'resumed')
            workspace: Workspace the agent belongs to
            metadata: Additional metadata about the event
            
        Returns:
            The recorded event dictionary
        """
        event = {
            'timestamp': datetime.now().isoformat(),
            'type': 'lifecycle',
            'lifecycle_event': event_type,
            'agent': agent_name,
            'workspace': workspace,
            'metadata': metadata or {}
        }
        
        # Write to JSONL file (only if directory exists)
        try:
            if self.history_file.parent.exists():
                self._ensure_history_file_exists()
                with open(self.history_file, 'a') as f:
                    f.write(json.dumps(event) + '\n')
        except Exception as e:
            # Silently skip if .pylon directory doesn't exist
            pass
        
        return event
    
    def get_recent_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent communication history.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of recent events (newest first)
        """
        events = []
        
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            events.append(json.loads(line))
        except Exception as e:
            print(f"Warning: Failed to read communication history: {e}")
        
        # Return most recent events first
        return events[-limit:][::-1] if events else []
    
    def get_agent_history(self, agent_name: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get communication history for a specific agent.
        
        Args:
            agent_name: Name of the agent
            limit: Maximum number of events to return
            
        Returns:
            List of events involving the agent
        """
        agent_events = []
        
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            # Check if agent is involved
                            if (event.get('sender') == agent_name or 
                                event.get('recipient') == agent_name or
                                event.get('agent') == agent_name or
                                event.get('executor') == agent_name or
                                event.get('target') == agent_name):
                                agent_events.append(event)
        except Exception as e:
            print(f"Warning: Failed to read agent history: {e}")
        
        # Return most recent events first
        return agent_events[-limit:][::-1] if agent_events else []
    
    def get_workspace_history(self, workspace: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get communication history for a specific workspace.
        
        Args:
            workspace: Name of the workspace
            limit: Maximum number of events to return
            
        Returns:
            List of events in the workspace
        """
        workspace_events = []
        
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            # Check if event is in this workspace
                            # Agents in workspace have format: workspace_N
                            if (event.get('workspace') == workspace or
                                (event.get('sender') and event.get('sender').startswith(f"{workspace}_")) or
                                (event.get('recipient') and event.get('recipient').startswith(f"{workspace}_")) or
                                (event.get('agent') and event.get('agent').startswith(f"{workspace}_")) or
                                event.get('sender') == workspace or
                                event.get('recipient') == workspace):
                                workspace_events.append(event)
        except Exception as e:
            print(f"Warning: Failed to read workspace history: {e}")
        
        # Return most recent events first
        return workspace_events[-limit:][::-1] if workspace_events else []
    
    def get_task_completions(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent task completion events.
        
        Args:
            limit: Maximum number of completions to return
            
        Returns:
            List of task completion events
        """
        completions = []
        
        try:
            if self.history_file.exists():
                with open(self.history_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            event = json.loads(line)
                            if event.get('type') == 'task_complete':
                                completions.append(event)
        except Exception as e:
            print(f"Warning: Failed to read task completions: {e}")
        
        # Return most recent completions first
        return completions[-limit:][::-1] if completions else []
    
    def clear_history(self):
        """Clear all communication history."""
        try:
            if self.history_file.exists():
                self.history_file.unlink()
                self._ensure_history_file_exists()
        except Exception as e:
            print(f"Warning: Failed to clear history: {e}")


# Global instance for easy access
communication_history = CommunicationHistory()