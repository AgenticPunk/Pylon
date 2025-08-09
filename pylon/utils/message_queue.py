"""Message queue system for intelligent inter-agent communication."""

import asyncio
import time
import json
from typing import Dict, List, Optional, Any
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from pylon.utils.db_manager import DatabaseManager


@dataclass
class Message:
    """Represents a queued message."""
    content: str
    sender: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    priority: int = 0  # Higher priority messages delivered first
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        """Convert message to dictionary."""
        return {
            'content': self.content,
            'sender': self.sender,
            'timestamp': self.timestamp,
            'priority': self.priority,
            'metadata': self.metadata
        }


class MessageQueue:
    """Manages message queues for all sessions with intelligent batching and delivery."""
    
    def __init__(self):
        self.db = DatabaseManager()
        self.queues = defaultdict(deque)  # {session_id: deque of Message objects}
        self.session_states = {}  # {session_id: 'idle'|'busy'}
        self.last_activity = {}  # {session_id: timestamp}
        self.delivery_callbacks = {}  # {session_id: async callback function}
        
    def queue_message(self, target_session: str, content: str, sender: Optional[str] = None, 
                     priority: int = 0, metadata: Optional[Dict] = None) -> bool:
        """Queue a message for a session.
        
        Args:
            target_session: Session ID to send message to
            content: Message content
            sender: Optional sender session ID
            priority: Message priority (higher = more important)
            metadata: Optional metadata dict
            
        Returns:
            True if message was queued, False if session doesn't exist
        """
        message = Message(
            content=content,
            sender=sender,
            priority=priority,
            metadata=metadata or {}
        )
        
        # Check for special protocol messages
        if content.startswith("TASK_COMPLETE:"):
            message.priority = 10  # High priority for completion reports
            message.metadata['type'] = 'completion_report'
        
        # Add to queue sorted by priority
        queue = self.queues[target_session]
        
        # Insert based on priority (higher priority first)
        inserted = False
        for i, existing_msg in enumerate(queue):
            if message.priority > existing_msg.priority:
                queue.insert(i, message)
                inserted = True
                break
        
        if not inserted:
            queue.append(message)
            
        return True
    
    def get_queue_size(self, session_id: str) -> int:
        """Get number of queued messages for a session."""
        return len(self.queues.get(session_id, []))
    
    def clear_queue(self, session_id: str) -> int:
        """Clear all queued messages for a session.
        
        Returns:
            Number of messages cleared
        """
        if session_id in self.queues:
            count = len(self.queues[session_id])
            self.queues[session_id].clear()
            return count
        return 0
    
    def get_session_state(self, session_id: str) -> str:
        """Get current state of a session."""
        return self.session_states.get(session_id, 'idle')
    
    def set_session_state(self, session_id: str, state: str):
        """Set session state and trigger queue processing if becoming idle."""
        old_state = self.session_states.get(session_id, 'idle')
        self.session_states[session_id] = state
        self.last_activity[session_id] = time.time()
        
        # If transitioning to idle and has queued messages, prepare for delivery
        if old_state == 'busy' and state == 'idle':
            if self.get_queue_size(session_id) > 0:
                return self.prepare_batch_delivery(session_id)
        
        return None
    
    def prepare_batch_delivery(self, session_id: str) -> Optional[str]:
        """Prepare batched message for delivery when session becomes idle.
        
        Returns:
            Combined message string or None if no messages
        """
        queue = self.queues.get(session_id)
        if not queue:
            return None
        
        messages = []
        high_priority_messages = []
        
        # Process all queued messages
        while queue:
            msg = queue.popleft()
            if msg.priority >= 10:
                high_priority_messages.append(msg)
            else:
                messages.append(msg)
        
        # Build combined message
        if not messages and not high_priority_messages:
            return None
            
        combined_parts = []
        
        # High priority messages first
        if high_priority_messages:
            combined_parts.append("=== HIGH PRIORITY MESSAGES ===")
            for msg in high_priority_messages:
                if msg.metadata.get('type') == 'completion_report':
                    combined_parts.append(f"[COMPLETION REPORT from {msg.sender or 'unknown'}]")
                combined_parts.append(msg.content)
                combined_parts.append("")
        
        # Regular messages
        if messages:
            if high_priority_messages:
                combined_parts.append("=== QUEUED MESSAGES ===")
            else:
                combined_parts.append("=== MESSAGES RECEIVED WHILE BUSY ===")
                
            combined_parts.append(f"You received {len(messages)} message(s) while working:")
            combined_parts.append("")
            
            for i, msg in enumerate(messages, 1):
                if len(messages) > 1:
                    combined_parts.append(f"--- Message {i} ---")
                if msg.sender:
                    combined_parts.append(f"From: {msg.sender}")
                combined_parts.append(msg.content)
                combined_parts.append("")
        
        combined_parts.append("=== END OF MESSAGES ===")
        
        return "\n".join(combined_parts)
    
    def get_queue_status(self, session_id: str) -> Dict:
        """Get detailed status of a session's message queue."""
        queue = self.queues.get(session_id, deque())
        
        high_priority_count = sum(1 for msg in queue if msg.priority >= 10)
        normal_count = len(queue) - high_priority_count
        
        return {
            'total_messages': len(queue),
            'high_priority': high_priority_count,
            'normal_priority': normal_count,
            'session_state': self.get_session_state(session_id),
            'last_activity': self.last_activity.get(session_id, 0),
            'oldest_message_age': time.time() - queue[0].timestamp if queue else 0
        }
    
    def get_all_queues_status(self) -> Dict[str, Dict]:
        """Get status of all message queues."""
        status = {}
        for session_id in list(self.queues.keys()) + list(self.session_states.keys()):
            if self.get_queue_size(session_id) > 0 or session_id in self.session_states:
                status[session_id] = self.get_queue_status(session_id)
        return status
    
    async def register_delivery_callback(self, session_id: str, callback):
        """Register an async callback for message delivery."""
        self.delivery_callbacks[session_id] = callback
    
    async def deliver_queued_messages(self, session_id: str) -> bool:
        """Deliver queued messages using registered callback.
        
        Returns:
            True if messages were delivered, False otherwise
        """
        combined_message = self.prepare_batch_delivery(session_id)
        if not combined_message:
            return False
            
        callback = self.delivery_callbacks.get(session_id)
        if callback:
            await callback(session_id, combined_message)
            return True
            
        return False


# Global message queue instance
message_queue = MessageQueue()