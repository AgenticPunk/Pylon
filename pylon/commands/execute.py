"""Execute command for processing JSON configuration."""

import click
import json
import sys
import os
from pathlib import Path
from pylon.utils.config_parser import parse_config, load_config

@click.command()
@click.argument('config')
def execute(config):
    """Execute operations from JSON configuration.
    
    CONFIG can be either:
    - Path to a JSON file
    - JSON string
    """
    # Parse the configuration
    try:
        if os.path.exists(config):
            # It's a file path
            with open(config, 'r') as f:
                data = json.load(f)
        else:
            # Try to parse as JSON string
            data = json.loads(config)
    except json.JSONDecodeError as e:
        print(json.dumps({
            "status": "error",
            "message": f"Invalid JSON: {str(e)}"
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to load configuration: {str(e)}"
        }))
        sys.exit(1)
    
    # Validate the JSON structure
    if not isinstance(data, dict):
        print(json.dumps({
            "status": "error",
            "message": "Configuration must be a JSON object"
        }))
        sys.exit(1)
    
    # Check if it's a workflow with multiple steps
    if 'workflow' in data:
        execute_workflow(data['workflow'])
        return
    
    # Get the action
    action = data.get('action')
    if not action:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field: action"
        }))
        sys.exit(1)
    
    # Route to appropriate command
    if action == 'create':
        execute_create(data)
    elif action == 'add':
        execute_add(data)
    elif action == 'close':
        execute_close(data)
    elif action == 'list':
        execute_list(data)
    elif action == 'send-prompt':
        execute_send_prompt(data)
    elif action == 'stop':
        execute_stop(data)
    else:
        print(json.dumps({
            "status": "error",
            "message": f"Unknown action: {action}"
        }))
        sys.exit(1)

def execute_create(data):
    """Execute create command from JSON."""
    import iterm2
    
    # Parse configuration using new parser
    config = parse_config(data)
    
    # For advanced configurations with per-pane commands, call the function directly
    if config.agents and any(agent.get_command() != config.agents[0].get_command() for agent in config.agents):
        # Use direct function call for complex configurations
        result = None
        async def run(connection):
            nonlocal result
            from pylon.commands.create import create_session
            
            # Get commands for each pane
            commands = config.get_commands()
            
            result = await create_session(
                connection=connection,
                session_type='claude-code',
                panes=config.panes,
                layout=config.layout,
                command=commands[0] if commands else 'claude --dangerously-skip-permissions',
                fullscreen=config.fullscreen,
                working_dir=config.working_dir,
                window_alias=config.window_alias,
                pane_aliases=[a for a in config.get_pane_aliases() if a],
                commands=commands
            )
        
        try:
            iterm2.run_until_complete(run)
            print(json.dumps({
                "status": "success",
                "message": "Successfully created session with custom agent configurations",
                "codename": result['window_alias'],
                "data": result
            }))
        except Exception as e:
            print(json.dumps({
                "status": "error",
                "message": str(e)
            }))
            sys.exit(1)
    else:
        # Use CLI for simple configurations
        from pylon.commands.create import create
        from click.testing import CliRunner
        
        runner = CliRunner()
        args = []
        
        # Add window alias if provided
        if config.window_alias:
            args.append(config.window_alias)
        
        # Build options based on session type
        session_type = data.get('session_type', 'claude-code')
        if session_type == 'claude-code':
            args.append('--claude-code')
        elif session_type == 'gemini':
            args.append('--gemini')
        
        if config.panes:
            args.extend(['--panes', str(config.panes)])
        
        if config.layout:
            args.extend(['--layout', config.layout])
        
        # Handle commands
        commands = config.get_commands()
        if commands and commands[0] != 'claude --dangerously-skip-permissions':
            args.extend(['--command', commands[0]])
        
        if config.fullscreen:
            args.append('--fullscreen')
        
        if config.working_dir:
            args.extend(['--working-dir', config.working_dir])
        
        # Add pane aliases
        pane_aliases = config.get_pane_aliases()
        for alias in pane_aliases:
            if alias:
                args.extend(['--alias', alias])
        
        # Execute
        result = runner.invoke(create, args)
        
        # Output the result
        if result.exit_code == 0:
            # Parse and output the JSON result
            lines = result.output.strip().split('\n')
            for line in lines:
                print(line)
        else:
            sys.exit(result.exit_code)

def execute_add(data):
    """Execute add command from JSON."""
    from pylon.commands.add import add
    from click.testing import CliRunner
    
    runner = CliRunner()
    
    # Window alias is required
    if 'window_alias' not in data:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field for add: window_alias"
        }))
        sys.exit(1)
    
    args = [data['window_alias']]
    
    # Build options based on session type
    session_type = data.get('session_type')
    if session_type == 'claude-code' or data.get('claude_code'):
        args.append('--claude-code')
    elif session_type == 'gemini' or data.get('gemini'):
        args.append('--gemini')
    
    if 'command' in data:
        args.extend(['--command', data['command']])
    
    # Execute
    result = runner.invoke(add, args)
    
    if result.exit_code == 0:
        lines = result.output.strip().split('\n')
        for line in lines:
            print(line)
    else:
        sys.exit(result.exit_code)

def execute_close(data):
    """Execute close command from JSON."""
    from pylon.commands.close import close
    from click.testing import CliRunner
    
    runner = CliRunner()
    
    # Alias is required
    if 'alias' not in data:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field for close: alias"
        }))
        sys.exit(1)
    
    args = [data['alias']]
    
    # Execute
    result = runner.invoke(close, args)
    
    if result.exit_code == 0:
        lines = result.output.strip().split('\n')
        for line in lines:
            print(line)
    else:
        sys.exit(result.exit_code)

def execute_list(data):
    """Execute list command from JSON."""
    from pylon.commands.list import list_command as list_cmd
    from click.testing import CliRunner
    
    runner = CliRunner()
    args = []
    
    # Execute
    result = runner.invoke(list_cmd, args)
    
    if result.exit_code == 0:
        lines = result.output.strip().split('\n')
        for line in lines:
            print(line)
    else:
        sys.exit(result.exit_code)

def execute_send_prompt(data):
    """Execute send-prompt command from JSON."""
    from pylon.commands.send_prompt import send_prompt
    from click.testing import CliRunner
    
    runner = CliRunner()
    
    # Alias is required
    if 'alias' not in data:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field for send-prompt: alias"
        }))
        sys.exit(1)
    
    # Prompt is required
    if 'prompt' not in data:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field for send-prompt: prompt"
        }))
        sys.exit(1)
    
    args = [data['alias'], data['prompt']]
    
    # Build options
    if data.get('no_enter'):
        args.append('--no-enter')
    
    # Execute
    result = runner.invoke(send_prompt, args)
    
    if result.exit_code == 0:
        lines = result.output.strip().split('\n')
        for line in lines:
            print(line)
    else:
        sys.exit(result.exit_code)

def execute_stop(data):
    """Execute stop command from JSON."""
    from pylon.commands.stop import stop
    from click.testing import CliRunner
    
    runner = CliRunner()
    
    # Alias is required
    if 'alias' not in data:
        print(json.dumps({
            "status": "error",
            "message": "Missing required field for stop: alias"
        }))
        sys.exit(1)
    
    args = [data['alias']]
    
    # Build options
    if data.get('all'):
        args.append('--all')
    
    # Execute
    result = runner.invoke(stop, args)
    
    if result.exit_code == 0:
        lines = result.output.strip().split('\n')
        for line in lines:
            print(line)
    else:
        sys.exit(result.exit_code)

def execute_workflow(workflow_steps):
    """Execute a workflow of multiple commands in sequence."""
    import time
    
    if not isinstance(workflow_steps, list):
        print(json.dumps({
            "status": "error",
            "message": "Workflow must be a list of command objects"
        }))
        sys.exit(1)
    
    print(json.dumps({
        "status": "starting",
        "message": f"Executing workflow with {len(workflow_steps)} steps"
    }))
    
    for i, step in enumerate(workflow_steps):
        # Add delay if specified
        if 'delay' in step:
            delay = step.get('delay', 0)
            if delay > 0:
                print(json.dumps({
                    "status": "info",
                    "message": f"Waiting {delay} seconds before step {i+1}"
                }))
                time.sleep(delay)
        
        # Execute the step
        action = step.get('action')
        if not action:
            print(json.dumps({
                "status": "error",
                "message": f"Step {i+1} missing required field: action"
            }))
            sys.exit(1)
        
        print(json.dumps({
            "status": "info",
            "message": f"Executing step {i+1}: {action}"
        }))
        
        # Route to appropriate command
        if action == 'create':
            execute_create(step)
        elif action == 'add':
            execute_add(step)
        elif action == 'close':
            execute_close(step)
        elif action == 'list':
            execute_list(step)
        elif action == 'send-prompt':
            execute_send_prompt(step)
        elif action == 'stop':
            execute_stop(step)
        else:
            print(json.dumps({
                "status": "error",
                "message": f"Unknown action in step {i+1}: {action}"
            }))
            sys.exit(1)
    
    print(json.dumps({
        "status": "success",
        "message": f"Workflow completed: {len(workflow_steps)} steps executed"
    }))