"""View saved system prompts for agents."""

import click
import json
from pathlib import Path

@click.command()
@click.argument('agent_name', required=False)
@click.option('--list', 'list_all', is_flag=True, help='List all saved prompts')
def view_prompt(agent_name, list_all):
    """View saved system prompts for agents.
    
    AGENT_NAME is the name of the agent whose prompt to view.
    Use --list to see all available prompts.
    """
    # Look for prompts in .pylon/prompts directory
    prompts_dir = Path.cwd() / '.pylon' / 'prompts'
    
    if not prompts_dir.exists():
        print(json.dumps({
            "status": "error",
            "message": "No prompts directory found. Create agents first."
        }))
        return
    
    if list_all:
        # List all available prompts
        prompt_files = list(prompts_dir.glob('*_system_prompt.md'))
        if not prompt_files:
            print(json.dumps({
                "status": "info",
                "message": "No saved prompts found"
            }))
            return
        
        agents = []
        for f in prompt_files:
            agent = f.stem.replace('_system_prompt', '')
            agents.append({
                "agent": agent,
                "file": str(f),
                "size": f.stat().st_size
            })
        
        print(json.dumps({
            "status": "success",
            "data": {
                "prompts_directory": str(prompts_dir),
                "agents": agents
            }
        }, indent=2))
        return
    
    if not agent_name:
        print(json.dumps({
            "status": "error",
            "message": "Please provide an agent name or use --list"
        }))
        return
    
    # Look for specific agent's prompt
    prompt_file = prompts_dir / f"{agent_name}_system_prompt.md"
    
    if not prompt_file.exists():
        print(json.dumps({
            "status": "error",
            "message": f"No prompt found for agent: {agent_name}"
        }))
        return
    
    # Read and display the prompt
    with open(prompt_file, 'r') as f:
        content = f.read()
    
    print(json.dumps({
        "status": "success",
        "data": {
            "agent": agent_name,
            "file": str(prompt_file),
            "content": content
        }
    }, indent=2))