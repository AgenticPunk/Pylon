"""Configuration parser for flexible agent configurations."""

import json
from typing import Dict, List, Optional, Any
from pathlib import Path

class AgentConfig:
    """Represents configuration for a single agent/pane."""
    
    def __init__(self, config_dict: Dict[str, Any]):
        self.pane_alias = config_dict.get('pane_alias')
        self.type = config_dict.get('type', 'claude')
        self.config = config_dict.get('config', {})
        
    def get_command(self) -> str:
        """Get the full command with flags."""
        # Default command based on agent type
        if self.type == 'gemini':
            default_command = 'gemini'
        else:
            default_command = 'claude'
            
        base_command = self.config.get('command', default_command)
        flags = self.config.get('flags', {})
        
        # Build command parts
        parts = [base_command]
        
        for flag, value in flags.items():
            if isinstance(value, bool):
                if value:
                    parts.append(flag)
            elif isinstance(value, str):
                # Handle multi-word values properly
                if ' ' in value:
                    parts.append(f'{flag} "{value}"')
                else:
                    parts.append(f'{flag} {value}')
            else:
                parts.append(f'{flag} {value}')
        
        return ' '.join(parts)
    
    def get_environment(self) -> Dict[str, str]:
        """Get environment variables for this agent."""
        return self.config.get('environment', {})

class SessionConfig:
    """Represents a complete session configuration."""
    
    def __init__(self, config_dict: Dict[str, Any]):
        self.version = config_dict.get('version', '1.0')
        self.action = config_dict.get('action', 'create')
        self.window_alias = config_dict.get('window_alias')
        self.panes = config_dict.get('panes', 1)
        self.layout = config_dict.get('layout', 'horizontal')
        self.working_dir = config_dict.get('working_dir')
        self.fullscreen = config_dict.get('fullscreen', False)
        
        # Parse agents if provided
        self.agents = []
        if 'agents' in config_dict:
            for agent_config in config_dict['agents']:
                self.agents.append(AgentConfig(agent_config))
        
        # Legacy support
        if 'pane_aliases' in config_dict and not self.agents:
            # Convert old format to new format
            for i, alias in enumerate(config_dict['pane_aliases']):
                agent = {
                    'pane_alias': alias,
                    'type': 'claude',
                    'config': {
                        'command': config_dict.get('command', 'claude'),
                        'flags': {
                            '--dangerously-skip-permissions': True
                        }
                    }
                }
                self.agents.append(AgentConfig(agent))
        
        # Fill in missing agents with defaults
        while len(self.agents) < self.panes:
            agent = {
                'type': 'claude',
                'config': {
                    'command': 'claude',
                    'flags': {
                        '--dangerously-skip-permissions': True
                    }
                }
            }
            self.agents.append(AgentConfig(agent))
    
    def get_pane_aliases(self) -> List[Optional[str]]:
        """Get list of pane aliases."""
        return [agent.pane_alias for agent in self.agents[:self.panes]]
    
    def get_commands(self) -> List[str]:
        """Get list of commands for each pane."""
        return [agent.get_command() for agent in self.agents[:self.panes]]
    
    def to_legacy_format(self) -> Dict[str, Any]:
        """Convert to legacy format for backward compatibility."""
        result = {
            'action': self.action,
            'window_alias': self.window_alias,
            'panes': self.panes,
            'layout': self.layout,
            'fullscreen': self.fullscreen
        }
        
        if self.working_dir:
            result['working_dir'] = self.working_dir
        
        # Get pane aliases
        aliases = [a for a in self.get_pane_aliases() if a is not None]
        if aliases:
            result['pane_aliases'] = aliases
        
        # If all commands are the same, set a single command
        commands = self.get_commands()
        if commands and all(cmd == commands[0] for cmd in commands):
            # Don't set command if it's the default claude command
            if commands[0] != 'claude --dangerously-skip-permissions':
                result['command'] = commands[0]
        
        return result

def parse_config(config_data: Dict[str, Any]) -> SessionConfig:
    """Parse configuration data into SessionConfig object."""
    return SessionConfig(config_data)

def load_config(config_path: str) -> SessionConfig:
    """Load configuration from file."""
    with open(config_path, 'r') as f:
        data = json.load(f)
    return parse_config(data)

