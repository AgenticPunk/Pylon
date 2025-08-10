"""Team roster management for orchestrator memory persistence."""

import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any


class TeamRoster:
    """Manages team roster for orchestrator to track agents and their responsibilities."""
    
    def __init__(self, working_dir: Optional[Path] = None):
        """Initialize team roster manager.
        
        Args:
            working_dir: Working directory for roster files (defaults to current dir)
        """
        self.working_dir = working_dir or Path.cwd()
        self.roster_dir = self.working_dir / '.pylon'
        self.roster_file = self.roster_dir / 'TEAM_ROSTER.json'
        self.roster_md = self.roster_dir / 'TEAM_ROSTER.md'
        
        # Ensure directory exists
        self.roster_dir.mkdir(exist_ok=True)
        
        # Load or initialize roster
        self.roster = self._load_roster()
    
    def _load_roster(self) -> Dict[str, Any]:
        """Load existing roster or create new one."""
        if self.roster_file.exists():
            try:
                with open(self.roster_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                # If file is corrupted, start fresh
                return self._initialize_roster()
        else:
            return self._initialize_roster()
    
    def _initialize_roster(self) -> Dict[str, Any]:
        """Initialize a new roster structure."""
        return {
            'workspace': None,
            'created_at': datetime.now().isoformat(),
            'last_updated': datetime.now().isoformat(),
            'orchestrator': None,
            'active_agents': {},
            'closed_agents': {},
            'current_requirement': None,
            'requirement_history': [],
            'team_structure': {}
        }
    
    def _save_roster(self):
        """Save roster to JSON and markdown files."""
        # Update timestamp
        self.roster['last_updated'] = datetime.now().isoformat()
        
        # Save JSON
        with open(self.roster_file, 'w') as f:
            json.dump(self.roster, f, indent=2)
        
        # Generate and save markdown
        self._generate_markdown()
    
    def _generate_markdown(self):
        """Generate human-readable markdown version of roster."""
        lines = []
        lines.append("# 📋 TEAM ROSTER")
        lines.append(f"*Last Updated: {self.roster['last_updated']}*")
        lines.append("")
        
        # Workspace info
        if self.roster['workspace']:
            lines.append(f"## Workspace: {self.roster['workspace']}")
            lines.append("")
        
        # Current requirement
        if self.roster['current_requirement']:
            req = self.roster['current_requirement']
            lines.append("## 🎯 Current Major Requirement")
            lines.append(f"**Title**: {req.get('title', 'N/A')}")
            lines.append(f"**Status**: {req.get('status', 'N/A')}")
            lines.append(f"**Started**: {req.get('started_at', 'N/A')}")
            if req.get('description'):
                lines.append(f"**Description**: {req['description']}")
            lines.append("")
        
        # Orchestrator
        if self.roster['orchestrator']:
            orch = self.roster['orchestrator']
            lines.append("## 👑 Orchestrator")
            lines.append(f"- **Name**: {orch['name']}")
            lines.append(f"- **Created**: {orch['created_at']}")
            lines.append(f"- **Role**: {orch.get('role', 'Team Leader & Manager')}")
            lines.append("")
        
        # Active agents
        if self.roster['active_agents']:
            lines.append("## 👥 Active Team Members")
            lines.append("")
            
            for agent_name, agent_info in sorted(self.roster['active_agents'].items()):
                lines.append(f"### {agent_name}")
                lines.append(f"- **Status**: {agent_info.get('status', 'ACTIVE')}")
                lines.append(f"- **Created**: {agent_info['created_at']}")
                lines.append(f"- **Role**: {agent_info.get('role', 'Specialist')}")
                
                if agent_info.get('responsibilities'):
                    lines.append(f"- **Responsibilities**:")
                    for resp in agent_info['responsibilities']:
                        lines.append(f"  - {resp}")
                
                if agent_info.get('current_task'):
                    lines.append(f"- **Current Task**: {agent_info['current_task']}")
                
                if agent_info.get('dependencies'):
                    lines.append(f"- **Dependencies**: {', '.join(agent_info['dependencies'])}")
                
                if agent_info.get('completed_tasks'):
                    lines.append(f"- **Completed Tasks**:")
                    for task in agent_info['completed_tasks']:
                        lines.append(f"  - ✅ {task}")
                
                lines.append("")
        else:
            lines.append("## 👥 Active Team Members")
            lines.append("*No active agents*")
            lines.append("")
        
        # Team structure
        if self.roster['team_structure']:
            lines.append("## 🏗️ Team Structure")
            for team_name, team_info in self.roster['team_structure'].items():
                lines.append(f"### {team_name}")
                lines.append(f"- **Purpose**: {team_info.get('purpose', 'N/A')}")
                lines.append(f"- **Members**: {', '.join(team_info.get('members', []))}")
                lines.append("")
        
        # Requirement history
        if self.roster['requirement_history']:
            lines.append("## 📜 Requirement History")
            for req in self.roster['requirement_history'][-5:]:  # Show last 5
                lines.append(f"- **{req['title']}** ({req['status']}) - {req['completed_at'] if req.get('completed_at') else 'In Progress'}")
            lines.append("")
        
        # Closed agents summary
        if self.roster['closed_agents']:
            lines.append("## 🗄️ Previously Closed Agents")
            lines.append(f"*Total: {len(self.roster['closed_agents'])} agents*")
            
            # Show last 5 closed agents
            closed_list = sorted(
                self.roster['closed_agents'].items(),
                key=lambda x: x[1].get('closed_at', ''),
                reverse=True
            )[:5]
            
            for agent_name, agent_info in closed_list:
                lines.append(f"- {agent_name}: {agent_info.get('role', 'Specialist')} (closed: {agent_info.get('closed_at', 'N/A')[:10]})")
            lines.append("")
        
        # Quick reference commands
        lines.append("## 🛠️ Quick Commands")
        lines.append("```bash")
        lines.append("# List all active agents")
        lines.append("pylon list")
        lines.append("")
        lines.append("# Check specific agent status")
        lines.append("cat .pylon/TEAM_ROSTER.md")
        lines.append("")
        lines.append("# Send message to agent")
        lines.append("pylon send-prompt [agent_name] \"message\"")
        lines.append("```")
        
        # Write to file
        with open(self.roster_md, 'w') as f:
            f.write('\n'.join(lines))
    
    def set_workspace(self, workspace_name: str):
        """Set the workspace name."""
        self.roster['workspace'] = workspace_name
        self._save_roster()
    
    def add_orchestrator(self, name: str, role: str = "Team Leader & Manager"):
        """Add or update orchestrator information."""
        self.roster['orchestrator'] = {
            'name': name,
            'role': role,
            'created_at': datetime.now().isoformat()
        }
        self._save_roster()
    
    def add_agent(self, name: str, role: str = "Specialist", 
                  responsibilities: List[str] = None, 
                  dependencies: List[str] = None,
                  team: str = None):
        """Add a new agent to the active roster.
        
        Args:
            name: Agent name (e.g., workspace_1)
            role: Agent's role description
            responsibilities: List of responsibilities
            dependencies: List of agent names this agent depends on
            team: Team name this agent belongs to
        """
        self.roster['active_agents'][name] = {
            'name': name,
            'role': role,
            'responsibilities': responsibilities or [],
            'dependencies': dependencies or [],
            'team': team,
            'status': 'ACTIVE',
            'created_at': datetime.now().isoformat(),
            'current_task': None,
            'completed_tasks': []
        }
        
        # Update team structure if team is specified
        if team:
            if team not in self.roster['team_structure']:
                self.roster['team_structure'][team] = {
                    'purpose': '',
                    'members': []
                }
            if name not in self.roster['team_structure'][team]['members']:
                self.roster['team_structure'][team]['members'].append(name)
        
        self._save_roster()
    
    def update_agent_status(self, name: str, status: str):
        """Update agent's status (ACTIVE, WORKING, WAITING, COMPLETE)."""
        if name in self.roster['active_agents']:
            self.roster['active_agents'][name]['status'] = status
            self._save_roster()
    
    def update_agent_task(self, name: str, task: str):
        """Update agent's current task."""
        if name in self.roster['active_agents']:
            self.roster['active_agents'][name]['current_task'] = task
            self._save_roster()
    
    def complete_agent_task(self, name: str, task: str):
        """Mark a task as completed for an agent."""
        if name in self.roster['active_agents']:
            agent = self.roster['active_agents'][name]
            if 'completed_tasks' not in agent:
                agent['completed_tasks'] = []
            agent['completed_tasks'].append(task)
            agent['current_task'] = None
            agent['status'] = 'ACTIVE'
            self._save_roster()
    
    def close_agent(self, name: str, reason: str = "Task completed"):
        """Move agent from active to closed."""
        if name in self.roster['active_agents']:
            agent = self.roster['active_agents'].pop(name)
            agent['closed_at'] = datetime.now().isoformat()
            agent['close_reason'] = reason
            self.roster['closed_agents'][name] = agent
            
            # Remove from team structure
            for team in self.roster['team_structure'].values():
                if name in team.get('members', []):
                    team['members'].remove(name)
            
            self._save_roster()
    
    def set_current_requirement(self, title: str, description: str = None, scope: str = "MAJOR"):
        """Set the current major requirement being worked on."""
        self.roster['current_requirement'] = {
            'title': title,
            'description': description,
            'scope': scope,
            'status': 'IN_PROGRESS',
            'started_at': datetime.now().isoformat()
        }
        self._save_roster()
    
    def complete_current_requirement(self):
        """Mark current requirement as complete and move to history."""
        if self.roster['current_requirement']:
            req = self.roster['current_requirement']
            req['status'] = 'COMPLETE'
            req['completed_at'] = datetime.now().isoformat()
            self.roster['requirement_history'].append(req)
            self.roster['current_requirement'] = None
            self._save_roster()
    
    def add_team(self, team_name: str, purpose: str, members: List[str] = None):
        """Add or update a team structure."""
        self.roster['team_structure'][team_name] = {
            'purpose': purpose,
            'members': members or []
        }
        self._save_roster()
    
    def get_agent_info(self, name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific agent."""
        if name in self.roster['active_agents']:
            return self.roster['active_agents'][name]
        elif name in self.roster['closed_agents']:
            return self.roster['closed_agents'][name]
        return None
    
    def get_active_agents(self) -> Dict[str, Any]:
        """Get all active agents."""
        return self.roster['active_agents']
    
    def get_team_members(self, team_name: str) -> List[str]:
        """Get members of a specific team."""
        if team_name in self.roster['team_structure']:
            return self.roster['team_structure'][team_name].get('members', [])
        return []
    
    def get_agents_by_status(self, status: str) -> List[str]:
        """Get agents with specific status."""
        return [
            name for name, info in self.roster['active_agents'].items()
            if info.get('status') == status
        ]
    
    def clear_roster(self):
        """Clear the entire roster (use with caution)."""
        self.roster = self._initialize_roster()
        self._save_roster()