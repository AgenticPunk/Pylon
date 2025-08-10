"""Task board system for dynamic task and assignment tracking."""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import hashlib


class TaskBoard:
    """Simple task board system for tracking assignments and progress."""
    
    def __init__(self, working_dir: Optional[Path] = None):
        """Initialize task board.
        
        Args:
            working_dir: Working directory for task files (defaults to current dir)
        """
        self.working_dir = working_dir or Path.cwd()
        self.board_dir = self.working_dir / '.pylon' / 'tasks'
        
        # Ensure directory exists
        self.board_dir.mkdir(parents=True, exist_ok=True)
        
        # Main board file
        self.board_file = self.board_dir / 'TASK_BOARD.md'
        self.board_json = self.board_dir / 'board.json'
        
        # Load or initialize board
        self.board = self._load_board()
    
    def _load_board(self) -> Dict[str, Any]:
        """Load existing board or create new one."""
        if self.board_json.exists():
            try:
                with open(self.board_json, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return self._initialize_board()
        else:
            return self._initialize_board()
    
    def _initialize_board(self) -> Dict[str, Any]:
        """Initialize a new task board."""
        return {
            'created_at': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'current_sprint': None,
            'tasks': {},
            'assignments': {},
            'comments': {},
            'requirements': {}
        }
    
    def _generate_task_id(self) -> str:
        """Generate a unique task ID."""
        timestamp = datetime.now().isoformat()
        hash_obj = hashlib.md5(timestamp.encode())
        return f"TASK-{hash_obj.hexdigest()[:8].upper()}"
    
    def _save_board(self):
        """Save board to files."""
        self.board['last_updated'] = datetime.now().isoformat()
        
        # Save JSON
        with open(self.board_json, 'w') as f:
            json.dump(self.board, f, indent=2)
        
        # Generate markdown
        self._generate_markdown()
        
        # Generate individual task files
        self._generate_task_files()
    
    def _generate_markdown(self):
        """Generate main task board markdown."""
        lines = []
        lines.append("# 📋 TASK BOARD")
        lines.append(f"*Last Updated: {self.board['last_updated']}*")
        lines.append("")
        
        # Current sprint/requirement
        if self.board['current_sprint']:
            lines.append(f"## 🎯 Current Sprint: {self.board['current_sprint']}")
            lines.append("")
        
        # Group tasks by status
        todo_tasks = []
        in_progress_tasks = []
        review_tasks = []
        done_tasks = []
        blocked_tasks = []
        
        for task_id, task in self.board['tasks'].items():
            status = task.get('status', 'TODO')
            if status == 'TODO':
                todo_tasks.append((task_id, task))
            elif status == 'IN_PROGRESS':
                in_progress_tasks.append((task_id, task))
            elif status == 'REVIEW':
                review_tasks.append((task_id, task))
            elif status == 'DONE':
                done_tasks.append((task_id, task))
            elif status == 'BLOCKED':
                blocked_tasks.append((task_id, task))
        
        # TODO tasks
        if todo_tasks:
            lines.append("## 📝 TODO")
            for task_id, task in todo_tasks:
                assignee = task.get('assignee', 'Unassigned')
                lines.append(f"- **[{task_id}]** {task['title']} → *{assignee}*")
                if task.get('priority') == 'HIGH':
                    lines.append(f"  🔴 HIGH PRIORITY")
            lines.append("")
        
        # In Progress tasks
        if in_progress_tasks:
            lines.append("## 🚀 IN PROGRESS")
            for task_id, task in in_progress_tasks:
                assignee = task.get('assignee', 'Unknown')
                lines.append(f"- **[{task_id}]** {task['title']} → *{assignee}*")
                if task.get('started_at'):
                    lines.append(f"  Started: {task['started_at'][:10]}")
            lines.append("")
        
        # Review tasks
        if review_tasks:
            lines.append("## 👀 IN REVIEW")
            for task_id, task in review_tasks:
                assignee = task.get('assignee', 'Unknown')
                reviewer = task.get('reviewer', 'Pending')
                lines.append(f"- **[{task_id}]** {task['title']} → *{assignee}* (Reviewer: {reviewer})")
            lines.append("")
        
        # Blocked tasks
        if blocked_tasks:
            lines.append("## 🚫 BLOCKED")
            for task_id, task in blocked_tasks:
                assignee = task.get('assignee', 'Unknown')
                lines.append(f"- **[{task_id}]** {task['title']} → *{assignee}*")
                if task.get('blocked_reason'):
                    lines.append(f"  Reason: {task['blocked_reason']}")
            lines.append("")
        
        # Done tasks (last 5)
        if done_tasks:
            lines.append("## ✅ RECENTLY COMPLETED")
            for task_id, task in done_tasks[-5:]:
                lines.append(f"- ~~[{task_id}] {task['title']}~~ ({task.get('completed_at', 'N/A')[:10]})")
            lines.append("")
        
        # Agent assignments summary
        if self.board['assignments']:
            lines.append("## 👥 AGENT ASSIGNMENTS")
            for agent, task_ids in self.board['assignments'].items():
                active_tasks = [tid for tid in task_ids if self.board['tasks'].get(tid, {}).get('status') != 'DONE']
                if active_tasks:
                    lines.append(f"- **{agent}**: {len(active_tasks)} active task(s)")
                    for tid in active_tasks[:3]:  # Show first 3
                        task = self.board['tasks'].get(tid, {})
                        lines.append(f"  - [{tid}] {task.get('title', 'Unknown')}")
            lines.append("")
        
        # Quick commands
        lines.append("## 🛠️ QUICK REFERENCE")
        lines.append("```bash")
        lines.append("# View task details")
        lines.append("cat .pylon/tasks/TASK-XXXXXXXX.md")
        lines.append("")
        lines.append("# View full board")
        lines.append("cat .pylon/tasks/TASK_BOARD.md")
        lines.append("")
        lines.append("# Check agent's tasks")
        lines.append("ls .pylon/tasks/ | grep [agent_name]")
        lines.append("```")
        
        # Write to file
        with open(self.board_file, 'w') as f:
            f.write('\n'.join(lines))
    
    def _generate_task_files(self):
        """Generate individual task files for each task."""
        for task_id, task in self.board['tasks'].items():
            task_file = self.board_dir / f"{task_id}.md"
            
            lines = []
            lines.append(f"# {task_id}: {task['title']}")
            lines.append("")
            lines.append(f"**Status**: {task.get('status', 'TODO')}")
            lines.append(f"**Assignee**: {task.get('assignee', 'Unassigned')}")
            lines.append(f"**Priority**: {task.get('priority', 'NORMAL')}")
            lines.append(f"**Created**: {task.get('created_at', 'Unknown')}")
            
            if task.get('started_at'):
                lines.append(f"**Started**: {task['started_at']}")
            if task.get('completed_at'):
                lines.append(f"**Completed**: {task['completed_at']}")
            
            lines.append("")
            
            # Description
            if task.get('description'):
                lines.append("## Description")
                lines.append(task['description'])
                lines.append("")
            
            # Requirements
            if task.get('requirements'):
                lines.append("## Requirements")
                for req in task['requirements']:
                    lines.append(f"- {req}")
                lines.append("")
            
            # Dependencies
            if task.get('dependencies'):
                lines.append("## Dependencies")
                for dep in task['dependencies']:
                    lines.append(f"- {dep}")
                lines.append("")
            
            # Comments
            task_comments = self.board['comments'].get(task_id, [])
            if task_comments:
                lines.append("## Comments")
                for comment in task_comments:
                    lines.append(f"**{comment['author']}** ({comment['timestamp'][:16]}):")
                    lines.append(f"> {comment['text']}")
                    lines.append("")
            
            # Updates
            if task.get('updates'):
                lines.append("## Updates")
                for update in task['updates']:
                    lines.append(f"- {update['timestamp'][:16]}: {update['message']}")
                lines.append("")
            
            # Write file
            with open(task_file, 'w') as f:
                f.write('\n'.join(lines))
            
            # Also create agent-specific symlink if assigned
            if task.get('assignee') and task.get('assignee') != 'Unassigned':
                agent_file = self.board_dir / f"{task['assignee']}_{task_id}.md"
                if not agent_file.exists():
                    try:
                        agent_file.symlink_to(task_file)
                    except:
                        # If symlink fails, copy content
                        with open(agent_file, 'w') as f:
                            f.write('\n'.join(lines))
    
    def create_task(self, title: str, description: str = None, 
                   assignee: str = None, priority: str = "NORMAL",
                   requirements: List[str] = None, dependencies: List[str] = None) -> str:
        """Create a new task.
        
        Returns:
            Task ID
        """
        task_id = self._generate_task_id()
        
        self.board['tasks'][task_id] = {
            'title': title,
            'description': description,
            'status': 'TODO',
            'assignee': assignee or 'Unassigned',
            'priority': priority,
            'requirements': requirements or [],
            'dependencies': dependencies or [],
            'created_at': datetime.now().isoformat(),
            'updates': []
        }
        
        # Update assignments
        if assignee and assignee != 'Unassigned':
            if assignee not in self.board['assignments']:
                self.board['assignments'][assignee] = []
            self.board['assignments'][assignee].append(task_id)
        
        self._save_board()
        return task_id
    
    def update_task_status(self, task_id: str, status: str, message: str = None):
        """Update task status."""
        if task_id in self.board['tasks']:
            task = self.board['tasks'][task_id]
            old_status = task.get('status')
            task['status'] = status
            
            # Add timestamps
            if status == 'IN_PROGRESS' and old_status != 'IN_PROGRESS':
                task['started_at'] = datetime.now().isoformat()
            elif status == 'DONE':
                task['completed_at'] = datetime.now().isoformat()
            
            # Add update
            task['updates'] = task.get('updates', [])
            task['updates'].append({
                'timestamp': datetime.now().isoformat(),
                'message': message or f"Status changed from {old_status} to {status}"
            })
            
            self._save_board()
    
    def assign_task(self, task_id: str, assignee: str):
        """Assign or reassign a task."""
        if task_id in self.board['tasks']:
            task = self.board['tasks'][task_id]
            old_assignee = task.get('assignee')
            
            # Remove from old assignee
            if old_assignee and old_assignee in self.board['assignments']:
                if task_id in self.board['assignments'][old_assignee]:
                    self.board['assignments'][old_assignee].remove(task_id)
            
            # Add to new assignee
            task['assignee'] = assignee
            if assignee not in self.board['assignments']:
                self.board['assignments'][assignee] = []
            self.board['assignments'][assignee].append(task_id)
            
            # Add update
            task['updates'] = task.get('updates', [])
            task['updates'].append({
                'timestamp': datetime.now().isoformat(),
                'message': f"Reassigned from {old_assignee} to {assignee}"
            })
            
            self._save_board()
    
    def add_comment(self, task_id: str, author: str, text: str):
        """Add a comment to a task."""
        if task_id not in self.board['comments']:
            self.board['comments'][task_id] = []
        
        self.board['comments'][task_id].append({
            'author': author,
            'text': text,
            'timestamp': datetime.now().isoformat()
        })
        
        self._save_board()
    
    def block_task(self, task_id: str, reason: str):
        """Mark a task as blocked."""
        if task_id in self.board['tasks']:
            task = self.board['tasks'][task_id]
            task['status'] = 'BLOCKED'
            task['blocked_reason'] = reason
            
            # Add update
            task['updates'] = task.get('updates', [])
            task['updates'].append({
                'timestamp': datetime.now().isoformat(),
                'message': f"Blocked: {reason}"
            })
            
            self._save_board()
    
    def set_current_sprint(self, sprint_name: str):
        """Set the current sprint/requirement being worked on."""
        self.board['current_sprint'] = sprint_name
        self._save_board()
    
    def get_agent_tasks(self, agent_name: str) -> List[Dict[str, Any]]:
        """Get all tasks assigned to an agent."""
        task_ids = self.board['assignments'].get(agent_name, [])
        return [
            {'id': tid, **self.board['tasks'][tid]}
            for tid in task_ids
            if tid in self.board['tasks']
        ]
    
    def get_tasks_by_status(self, status: str) -> List[Dict[str, Any]]:
        """Get all tasks with a specific status."""
        return [
            {'id': tid, **task}
            for tid, task in self.board['tasks'].items()
            if task.get('status') == status
        ]