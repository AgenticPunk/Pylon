"""Reset system prompt templates to built-in defaults."""

import click
from pylon.utils.template_manager import TemplateManager


@click.command(name='reset-system-prompt')
@click.argument('template', required=False, type=click.Choice(['orchestrator', 'spec-agent', 'agent']))
def reset_system_prompt(template):
    """Reset system prompt templates to built-in defaults.
    
    If TEMPLATE is specified, only that template will be reset.
    Otherwise, all templates will be reset to defaults.
    
    Templates are stored in ~/.pylon/prompts/
    
    Examples:
        pylon reset-system-prompt              # Reset all templates
        pylon reset-system-prompt orchestrator # Reset only orchestrator template
        pylon reset-system-prompt spec-agent   # Reset only spec-agent template
        pylon reset-system-prompt agent        # Reset only agent template
    """
    try:
        manager = TemplateManager()
        
        if template:
            # Reset specific template
            click.echo(f"Resetting {template} template to built-in default...")
            manager.reset_templates(template)
            click.echo(f"✓ Successfully reset {template} template")
        else:
            # Reset all templates
            click.echo("Resetting all templates to built-in defaults...")
            manager.reset_templates()
            click.echo("✓ Successfully reset all templates")
        
        # Show template locations
        click.echo(f"\nTemplates are stored in: {manager.user_dir}")
        
        # List current status
        click.echo("\nCurrent templates:")
        status = manager.list_templates()
        for name, exists in status.items():
            if exists:
                click.echo(f"  ✓ {name}.md")
            else:
                click.echo(f"  ✗ {name}.md (missing)")
    
    except Exception as e:
        click.echo(f"Error resetting templates: {e}", err=True)
        raise click.Abort()


if __name__ == "__main__":
    reset_system_prompt()