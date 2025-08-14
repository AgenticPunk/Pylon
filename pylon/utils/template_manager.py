"""Template manager for Pylon prompt templates."""

import os
import shutil
from pathlib import Path
from typing import Dict, Optional
import string


class TemplateManager:
    """Manages prompt templates for Pylon agents."""
    
    def __init__(self):
        """Initialize the template manager."""
        # Get the built-in templates directory (in pylon package)
        self.builtin_dir = Path(__file__).parent.parent / 'prompts'
        
        # Get the user's templates directory (~/.pylon/prompts/)
        self.user_dir = Path.home() / '.pylon' / 'prompts'
        
        # Template files
        self.template_files = ['orchestrator.md', 'spec-agent.md', 'agent.md']
    
    def ensure_user_templates(self):
        """Ensure user has templates in ~/.pylon/prompts/, copying from built-in if needed."""
        # Create user directory if it doesn't exist
        self.user_dir.mkdir(parents=True, exist_ok=True)
        
        # Check and copy each template if it doesn't exist
        for template_file in self.template_files:
            user_template = self.user_dir / template_file
            builtin_template = self.builtin_dir / template_file
            
            if not user_template.exists() and builtin_template.exists():
                # Copy built-in template to user directory
                shutil.copy2(builtin_template, user_template)
                print(f"Created template: {user_template}")
    
    def reset_templates(self, template_name: Optional[str] = None):
        """Reset templates to built-in versions.
        
        Args:
            template_name: Specific template to reset (orchestrator, spec-agent, agent)
                          If None, resets all templates
        """
        # Create user directory if it doesn't exist
        self.user_dir.mkdir(parents=True, exist_ok=True)
        
        if template_name:
            # Reset specific template
            template_file = f"{template_name}.md"
            if template_file not in self.template_files:
                raise ValueError(f"Unknown template: {template_name}")
            
            builtin_template = self.builtin_dir / template_file
            user_template = self.user_dir / template_file
            
            if builtin_template.exists():
                shutil.copy2(builtin_template, user_template)
                print(f"Reset template: {user_template}")
            else:
                print(f"Built-in template not found: {builtin_template}")
        else:
            # Reset all templates
            for template_file in self.template_files:
                builtin_template = self.builtin_dir / template_file
                user_template = self.user_dir / template_file
                
                if builtin_template.exists():
                    shutil.copy2(builtin_template, user_template)
                    print(f"Reset template: {user_template}")
    
    def get_template(self, template_type: str) -> str:
        """Get template content from user directory.
        
        Args:
            template_type: Type of template (orchestrator, spec-agent, agent)
            
        Returns:
            Template content as string
        """
        # Ensure templates exist
        self.ensure_user_templates()
        
        template_file = f"{template_type}.md"
        user_template = self.user_dir / template_file
        
        if user_template.exists():
            with open(user_template, 'r') as f:
                return f.read()
        else:
            # Fallback to built-in if user template doesn't exist
            builtin_template = self.builtin_dir / template_file
            if builtin_template.exists():
                with open(builtin_template, 'r') as f:
                    return f.read()
            else:
                raise FileNotFoundError(f"Template not found: {template_type}")
    
    def substitute_variables(self, template: str, variables: Dict[str, str]) -> str:
        """Substitute $VARIABLE placeholders in template.
        
        Args:
            template: Template string with $VARIABLE placeholders
            variables: Dictionary of variable names to values
            
        Returns:
            Template with variables substituted
        """
        # Create a custom template class that uses $ for variables
        class DollarTemplate(string.Template):
            delimiter = '$'
            idpattern = r'[A-Z_][A-Z0-9_]*'  # Only uppercase variables
        
        # Create template and substitute
        tmpl = DollarTemplate(template)
        
        # Handle missing variables gracefully
        try:
            return tmpl.safe_substitute(variables)
        except KeyError as e:
            print(f"Warning: Missing variable in template: {e}")
            return tmpl.safe_substitute(variables)
    
    def build_prompt(self, template_type: str, variables: Dict[str, str]) -> str:
        """Build a prompt by loading template and substituting variables.
        
        Args:
            template_type: Type of template (orchestrator, spec-agent, agent)
            variables: Dictionary of variable names to values
            
        Returns:
            Complete prompt with variables substituted
        """
        # Get template
        template = self.get_template(template_type)
        
        # Substitute variables
        return self.substitute_variables(template, variables)
    
    def list_templates(self) -> Dict[str, bool]:
        """List available templates and their status.
        
        Returns:
            Dictionary of template name to exists status
        """
        status = {}
        for template_file in self.template_files:
            template_name = template_file.replace('.md', '')
            user_template = self.user_dir / template_file
            status[template_name] = user_template.exists()
        return status