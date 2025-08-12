"""Configuration manager for handling existing .pylon configurations."""

import os
import json
from pathlib import Path
from typing import Dict, Optional, Any

class ConfigManager:
    """Manages .pylon configuration files and reuses existing configurations."""
    
    def __init__(self, working_dir: str = None):
        """Initialize the config manager.
        
        Args:
            working_dir: Working directory path. Defaults to current directory.
        """
        self.working_dir = Path(working_dir) if working_dir else Path.cwd()
        self.pylon_dir = self.working_dir / '.pylon'
    
    def has_existing_config(self) -> bool:
        """Check if .pylon directory exists with configurations."""
        if not self.pylon_dir.exists():
            return False
        
        # Check for key configuration files
        key_files = [
            'SPECIFICATION.md',
            'TEAM_ROSTER.md',
            'PYLON.md',
            'workspace_config.json'
        ]
        
        # If any key file exists, we have existing config
        for file_name in key_files:
            if (self.pylon_dir / file_name).exists():
                return True
        
        # Check if prompts directory has any system prompts
        prompts_dir = self.pylon_dir / 'prompts'
        if prompts_dir.exists() and any(prompts_dir.glob('*_system_prompt.md')):
            return True
        
        return False
    
    def load_workspace_config(self) -> Optional[Dict[str, Any]]:
        """Load existing workspace configuration.
        
        Returns:
            Dictionary with workspace configuration or None if not found.
        """
        config_file = self.pylon_dir / 'workspace_config.json'
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return None
    
    def get_workspace_id_from_existing_config(self) -> Optional[str]:
        """Extract workspace ID from existing configuration files.
        
        Returns:
            The workspace ID if found, None otherwise.
        """
        # First check workspace_config.json
        config = self.load_workspace_config()
        if config and 'workspace_id' in config:
            return config['workspace_id']
        
        # Check existing prompts for workspace ID patterns
        prompts = self.get_existing_prompts()
        for agent_name, prompt_content in prompts.items():
            # Look for workspace ID in prompt content
            import re
            # Pattern: workspace_id: <id> or Workspace ID: <id>
            pattern = r'[Ww]orkspace[_ ]ID[:\s]+([a-f0-9]{8})'
            match = re.search(pattern, prompt_content)
            if match:
                return match.group(1)
        
        # Check TEAM_ROSTER.md for workspace ID
        roster = self.get_existing_team_roster()
        if roster:
            import re
            pattern = r'[Ww]orkspace[_ ]ID[:\s]+([a-f0-9]{8})'
            match = re.search(pattern, roster)
            if match:
                return match.group(1)
        
        return None
    
    def save_workspace_config(self, config: Dict[str, Any]):
        """Save workspace configuration.
        
        Args:
            config: Configuration dictionary to save.
        """
        self.pylon_dir.mkdir(exist_ok=True)
        config_file = self.pylon_dir / 'workspace_config.json'
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
    
    def get_existing_specification(self) -> Optional[str]:
        """Read existing SPECIFICATION.md file.
        
        Returns:
            Content of SPECIFICATION.md or None if not found.
        """
        spec_file = self.pylon_dir / 'SPECIFICATION.md'
        if spec_file.exists():
            return spec_file.read_text()
        return None
    
    def get_existing_team_roster(self) -> Optional[str]:
        """Read existing TEAM_ROSTER.md file.
        
        Returns:
            Content of TEAM_ROSTER.md or None if not found.
        """
        roster_file = self.pylon_dir / 'TEAM_ROSTER.md'
        if roster_file.exists():
            return roster_file.read_text()
        return None
    
    def get_existing_prompts(self) -> Dict[str, str]:
        """Load all existing system prompts.
        
        Returns:
            Dictionary mapping agent names to their system prompts.
        """
        prompts = {}
        prompts_dir = self.pylon_dir / 'prompts'
        if prompts_dir.exists():
            for prompt_file in prompts_dir.glob('*_system_prompt.md'):
                # Extract agent name from filename
                agent_name = prompt_file.stem.replace('_system_prompt', '')
                prompts[agent_name] = prompt_file.read_text()
        return prompts
    
    def get_workspace_context(self) -> Dict[str, Any]:
        """Get complete workspace context from existing configurations.
        
        Returns:
            Dictionary with all workspace context information.
        """
        context = {
            'has_existing_config': self.has_existing_config(),
            'workspace_config': self.load_workspace_config(),
            'specification': self.get_existing_specification(),
            'team_roster': self.get_existing_team_roster(),
            'existing_prompts': self.get_existing_prompts(),
            'pylon_dir': str(self.pylon_dir)
        }
        
        # Check for CLAUDE.md shared memory
        claude_file = self.working_dir / 'CLAUDE.md'
        if claude_file.exists():
            context['shared_memory'] = claude_file.read_text()
        
        # Check for task board
        task_board_file = self.pylon_dir / 'tasks' / 'TASK_BOARD.md'
        if task_board_file.exists():
            context['task_board'] = task_board_file.read_text()
        
        # Check for communication history
        history_file = self.pylon_dir / 'communication_history.jsonl'
        if history_file.exists():
            # Just note it exists, don't load all history
            context['has_communication_history'] = True
        
        return context
    
    def should_reuse_config(self) -> bool:
        """Determine if existing configuration should be reused.
        
        Returns:
            True if existing configuration should be reused, False otherwise.
        """
        if not self.has_existing_config():
            return False
        
        # Check if key files have meaningful content
        spec = self.get_existing_specification()
        roster = self.get_existing_team_roster()
        
        # If we have a specification or team roster with content, reuse
        if spec and len(spec.strip()) > 50:  # More than just headers
            return True
        if roster and len(roster.strip()) > 50:
            return True
        
        # If we have existing prompts, definitely reuse
        if self.get_existing_prompts():
            return True
        
        return False
    
    def create_recovery_prompt(self) -> str:
        """Create a recovery prompt for orchestrator to understand existing workspace.
        
        Returns:
            A prompt string for the orchestrator to catch up with existing configuration.
        """
        context = self.get_workspace_context()
        
        prompt_parts = [
            "## EXISTING WORKSPACE RECOVERY",
            "",
            "**CRITICAL**: This workspace already has existing configuration. You MUST:",
            "1. Read and understand all existing configuration files",
            "2. Continue from where the previous session left off",
            "3. Maintain consistency with existing specifications and team structure",
            "4. Preserve all existing agent roles and responsibilities",
            "",
            "### Existing Configuration Files to Check:",
            "```bash",
            "# Read existing specification",
            "cat .pylon/SPECIFICATION.md",
            "",
            "# Check current team roster",
            "cat .pylon/TEAM_ROSTER.md",
            "",
            "# Review project status",
            "cat .pylon/PYLON.md",
            "",
            "# Check shared memory",
            "cat CLAUDE.md",
            "",
            "# Review task assignments",
            "cat .pylon/tasks/TASK_BOARD.md",
            "```",
            "",
            "### Your First Actions:",
            "1. **READ** all existing configuration files listed above",
            "2. **UNDERSTAND** the current project state and team structure",
            "3. **IDENTIFY** which agents are already created and their roles",
            "4. **CONTINUE** the work based on existing specifications",
            "5. **MAINTAIN** consistency with established patterns and decisions",
            "",
            "**DO NOT** create new specifications or restructure the team unless explicitly requested.",
            "**DO** continue with the existing plan and coordinate with existing agents.",
        ]
        
        # Add specific notes if we found certain files
        if context.get('specification'):
            prompt_parts.append("")
            prompt_parts.append("**NOTE**: Found existing SPECIFICATION.md - Read this first to understand project goals.")
        
        if context.get('team_roster'):
            prompt_parts.append("")
            prompt_parts.append("**NOTE**: Found existing TEAM_ROSTER.md - These agents may already be active.")
        
        if context.get('existing_prompts'):
            prompt_parts.append("")
            prompt_parts.append(f"**NOTE**: Found {len(context['existing_prompts'])} existing agent prompts in .pylon/prompts/")
        
        return "\n".join(prompt_parts)