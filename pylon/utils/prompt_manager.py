"""System prompt management using files instead of command line arguments."""

import os
import json
import hashlib
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any


class PromptManager:
    """Manages system prompts through files to avoid shell interpretation issues."""
    
    def __init__(self, base_dir: Optional[str] = None):
        """Initialize prompt manager.
        
        Args:
            base_dir: Base directory for storing prompts. Defaults to ~/.pylon/prompts
        """
        if base_dir:
            self.base_dir = Path(base_dir)
        else:
            self.base_dir = Path.home() / '.pylon' / 'prompts'
        
        # Create directory if it doesn't exist
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # Directory for active session prompts
        self.active_dir = self.base_dir / 'active'
        self.active_dir.mkdir(exist_ok=True)
        
        # Directory for templates
        self.templates_dir = self.base_dir / 'templates'
        self.templates_dir.mkdir(exist_ok=True)
    
    def save_prompt(self, session_id: str, prompt_text: str) -> str:
        """Save a system prompt to a file and return the file path.
        
        Args:
            session_id: Unique identifier for the session
            prompt_text: The system prompt text
            
        Returns:
            Path to the saved prompt file
        """
        # Create filename based on session ID
        filename = f"{session_id}.prompt"
        filepath = self.active_dir / filename
        
        # Save the prompt
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(prompt_text)
        
        return str(filepath)
    
    def load_prompt(self, session_id: str) -> Optional[str]:
        """Load a system prompt from file.
        
        Args:
            session_id: Session identifier
            
        Returns:
            The prompt text or None if not found
        """
        filepath = self.active_dir / f"{session_id}.prompt"
        
        if filepath.exists():
            with open(filepath, 'r', encoding='utf-8') as f:
                return f.read()
        
        return None
    
    def create_prompt_config(self, session_id: str, workspace: str, agent_name: str,
                           role: str, custom_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Create a prompt configuration for a session.
        
        Args:
            session_id: Session identifier
            workspace: Workspace name
            agent_name: Agent name
            role: Role (orchestrator or sub-session)
            custom_prompt: Additional custom prompt
            
        Returns:
            Configuration dictionary
        """
        config = {
            'session_id': session_id,
            'workspace': workspace,
            'agent_name': agent_name,
            'role': role,
            'custom_prompt': custom_prompt,
            'created_at': os.path.getmtime(self.active_dir / f"{session_id}.prompt") 
                         if (self.active_dir / f"{session_id}.prompt").exists() else None
        }
        
        # Save config
        config_path = self.active_dir / f"{session_id}.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        return config
    
    def get_prompt_env_var(self, session_id: str) -> str:
        """Get environment variable name for a session's prompt.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Environment variable name
        """
        # Create a safe env var name
        safe_id = session_id.replace('-', '_').replace('.', '_').upper()
        return f"PYLON_PROMPT_{safe_id}"
    
    def set_prompt_env(self, session_id: str, prompt_text: str) -> str:
        """Set system prompt as environment variable.
        
        Args:
            session_id: Session identifier
            prompt_text: The system prompt
            
        Returns:
            The environment variable name
        """
        env_var = self.get_prompt_env_var(session_id)
        os.environ[env_var] = prompt_text
        return env_var
    
    def cleanup_session(self, session_id: str):
        """Clean up prompt files for a session.
        
        Args:
            session_id: Session identifier
        """
        # Remove prompt file
        prompt_file = self.active_dir / f"{session_id}.prompt"
        if prompt_file.exists():
            prompt_file.unlink()
        
        # Remove config file
        config_file = self.active_dir / f"{session_id}.json"
        if config_file.exists():
            config_file.unlink()
        
        # Clean environment variable
        env_var = self.get_prompt_env_var(session_id)
        if env_var in os.environ:
            del os.environ[env_var]
    
    def cleanup_old_prompts(self, max_age_hours: float = 24):
        """Clean up old prompt files.
        
        Args:
            max_age_hours: Maximum age in hours before cleanup
        """
        import time
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        
        for prompt_file in self.active_dir.glob("*.prompt"):
            if current_time - prompt_file.stat().st_mtime > max_age_seconds:
                prompt_file.unlink()
                
                # Also remove associated config
                config_file = prompt_file.with_suffix('.json')
                if config_file.exists():
                    config_file.unlink()


# Global prompt manager instance
prompt_manager = PromptManager()