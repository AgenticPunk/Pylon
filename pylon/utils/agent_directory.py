"""Agent directory management for private workspace."""

import os
import shutil
from pathlib import Path
from typing import Optional, Dict, List
import json
from datetime import datetime


class AgentDirectoryManager:
    """Manages private directories for each agent."""
    
    def __init__(self, workspace_path: Optional[str] = None):
        """Initialize the agent directory manager.
        
        Args:
            workspace_path: Path to the workspace directory. Defaults to current directory.
        """
        self.workspace_path = Path(workspace_path) if workspace_path else Path.cwd()
        self.pylon_dir = self.workspace_path / '.pylon'
        self.agents_dir = self.pylon_dir / 'agents'
        
        # Ensure base directories exist
        self.agents_dir.mkdir(parents=True, exist_ok=True)
    
    def create_agent_directory(self, agent_id: str, agent_name: str, 
                             role: str = "specialist", metadata: Optional[Dict] = None) -> Path:
        """Create a private directory for an agent with standard structure.
        
        Args:
            agent_id: Unique agent identifier (e.g., 'workspace_1_uuid')
            agent_name: Agent name (e.g., 'workspace_1')
            role: Agent role (orchestrator or specialist)
            metadata: Additional metadata about the agent
            
        Returns:
            Path to the created agent directory
        """
        # Create agent's private directory
        agent_dir = self.agents_dir / agent_id
        agent_dir.mkdir(parents=True, exist_ok=True)
        
        # Create standard subdirectories
        subdirs = [
            'memory',      # For agent's private memory files
            'workspace',   # For agent's working files and temp scripts
            'tests',       # For test scripts
            'outputs',     # For generated outputs
            'logs',        # For agent's logs
            'context'      # For context and state files
        ]
        
        for subdir in subdirs:
            (agent_dir / subdir).mkdir(exist_ok=True)
        
        # Create agent info file
        agent_info = {
            'agent_id': agent_id,
            'agent_name': agent_name,
            'role': role,
            'created_at': datetime.now().isoformat(),
            'workspace_path': str(self.workspace_path),
            'metadata': metadata or {}
        }
        
        info_file = agent_dir / 'agent_info.json'
        with open(info_file, 'w') as f:
            json.dump(agent_info, f, indent=2)
        
        # Create initial memory file
        memory_file = agent_dir / 'memory' / 'README.md'
        with open(memory_file, 'w') as f:
            f.write(f"""# Agent {agent_name} Private Memory

## Agent Information
- **ID**: {agent_id}
- **Name**: {agent_name}
- **Role**: {role}
- **Created**: {agent_info['created_at']}

## Purpose
This directory contains private memory and working files for agent {agent_name}.

## Directory Structure
- `memory/` - Private memory files and notes
- `workspace/` - Working files and temporary scripts
- `tests/` - Test scripts and test data
- `outputs/` - Generated outputs and artifacts
- `logs/` - Agent activity logs
- `context/` - Saved context and state

## Usage
- Write important discoveries here that only you need to remember
- Keep implementation notes and TODOs
- Store intermediate results and calculations
- Save useful code snippets for reuse
""")
        
        # Create a workspace README
        workspace_readme = agent_dir / 'workspace' / 'README.md'
        with open(workspace_readme, 'w') as f:
            f.write(f"""# {agent_name} Workspace

This is your private workspace for temporary files, scripts, and experiments.

## Guidelines
- Create test scripts here before implementing
- Store temporary calculations and data
- Keep work-in-progress code
- Organize by task or feature

## Note
Files in this directory are private to {agent_name} and not shared with other agents.
""")
        
        return agent_dir
    
    def get_agent_directory(self, agent_id: str) -> Optional[Path]:
        """Get the directory path for an agent.
        
        Args:
            agent_id: The agent's unique identifier
            
        Returns:
            Path to agent directory if it exists, None otherwise
        """
        agent_dir = self.agents_dir / agent_id
        return agent_dir if agent_dir.exists() else None
    
    def list_agent_directories(self) -> List[Dict]:
        """List all agent directories with their info.
        
        Returns:
            List of dictionaries containing agent information
        """
        agents = []
        if not self.agents_dir.exists():
            return agents
        
        for agent_dir in self.agents_dir.iterdir():
            if agent_dir.is_dir():
                info_file = agent_dir / 'agent_info.json'
                if info_file.exists():
                    with open(info_file, 'r') as f:
                        agent_info = json.load(f)
                        agent_info['directory'] = str(agent_dir)
                        agents.append(agent_info)
        
        return sorted(agents, key=lambda x: x.get('created_at', ''))
    
    def archive_agent_directory(self, agent_id: str) -> Optional[Path]:
        """Archive an agent's directory when the agent is closed.
        
        Args:
            agent_id: The agent's unique identifier
            
        Returns:
            Path to archived directory if successful, None otherwise
        """
        agent_dir = self.agents_dir / agent_id
        if not agent_dir.exists():
            return None
        
        # Create archive directory if needed
        archive_dir = self.pylon_dir / 'archived_agents'
        archive_dir.mkdir(exist_ok=True)
        
        # Create timestamped archive name
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        archived_path = archive_dir / f"{agent_id}_{timestamp}"
        
        # Move directory to archive
        shutil.move(str(agent_dir), str(archived_path))
        
        # Add archive metadata
        archive_info = {
            'archived_at': datetime.now().isoformat(),
            'original_path': str(agent_dir),
            'archived_path': str(archived_path)
        }
        
        with open(archived_path / 'archive_info.json', 'w') as f:
            json.dump(archive_info, f, indent=2)
        
        return archived_path
    
    def cleanup_agent_directory(self, agent_id: str, archive: bool = True) -> bool:
        """Clean up an agent's directory.
        
        Args:
            agent_id: The agent's unique identifier
            archive: If True, archive the directory; if False, delete it
            
        Returns:
            True if successful, False otherwise
        """
        agent_dir = self.agents_dir / agent_id
        if not agent_dir.exists():
            return False
        
        if archive:
            result = self.archive_agent_directory(agent_id)
            return result is not None
        else:
            shutil.rmtree(agent_dir)
            return True
    
    def get_agent_memory_path(self, agent_id: str) -> Optional[Path]:
        """Get the memory directory path for an agent.
        
        Args:
            agent_id: The agent's unique identifier
            
        Returns:
            Path to memory directory if it exists
        """
        agent_dir = self.get_agent_directory(agent_id)
        if agent_dir:
            return agent_dir / 'memory'
        return None
    
    def get_agent_workspace_path(self, agent_id: str) -> Optional[Path]:
        """Get the workspace directory path for an agent.
        
        Args:
            agent_id: The agent's unique identifier
            
        Returns:
            Path to workspace directory if it exists
        """
        agent_dir = self.get_agent_directory(agent_id)
        if agent_dir:
            return agent_dir / 'workspace'
        return None
    
    def write_agent_log(self, agent_id: str, message: str, log_type: str = "info"):
        """Write to an agent's log file.
        
        Args:
            agent_id: The agent's unique identifier
            message: Log message
            log_type: Type of log (info, error, debug, etc.)
        """
        agent_dir = self.get_agent_directory(agent_id)
        if not agent_dir:
            return
        
        log_file = agent_dir / 'logs' / f"{datetime.now().strftime('%Y%m%d')}.log"
        timestamp = datetime.now().isoformat()
        
        with open(log_file, 'a') as f:
            f.write(f"[{timestamp}] [{log_type.upper()}] {message}\n")