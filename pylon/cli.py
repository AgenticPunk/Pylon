"""Main CLI entry point for Pylon."""

import click
import sys
import os
from pylon.commands import create, close, list, add, execute, send_prompt, stop, stdio, auto_continue, hook, view_prompt, deliver_queued_messages, continue_control, project_tracker, send_reliable, workspace_monitor, history, reset_system_prompt

def should_use_create_default():
    """Determine if we should default to 'create' command."""
    # If only 'pylon' with no arguments, default to create
    if len(sys.argv) == 1:
        return True
    
    # Check if first argument is --help or --version (don't default to create)
    if len(sys.argv) > 1 and sys.argv[1] in ['--help', '-h', '--version']:
        return False
    
    # Check if first argument after 'pylon' is not a known command
    if len(sys.argv) > 1 and not sys.argv[1].startswith('-'):
        known_commands = ['create', 'close', 'list', 'add', 'execute', 'send-prompt', 
                         'stop', 'stdio', 'auto-continue', 'disable-auto-continue',
                         'hook', 'view-prompt', 'deliver-queued-messages', 
                         'continue-control', 'project-tracker', 'send-reliable',
                         'workspace-monitor', 'history', 'clear-history', 'reset-system-prompt']
        if sys.argv[1] not in known_commands:
            # Not a known command, treat as workspace name for create
            return True
    
    return False

# Insert 'create' command if needed
if should_use_create_default():
    if len(sys.argv) == 1:
        # Just 'pylon' with no args - add 'create'
        sys.argv.append('create')
    elif sys.argv[1] != 'create':
        # 'pylon something' where something isn't a command - insert 'create'
        sys.argv.insert(1, 'create')

@click.group()
@click.version_option()
def cli():
    """Pylon - A modular CLI tool for managing development sessions with iTerm2.
    
    When invoked without a command, defaults to 'create'.
    
    Examples:
        pylon myproject --claude-code     # Same as: pylon create myproject --claude-code
        pylon test --panes 3              # Same as: pylon create test --panes 3
        pylon --help                      # Show this help message
        pylon create --help               # Show create command help
    """
    pass

# Register commands
cli.add_command(create.create)
cli.add_command(close.close)
cli.add_command(list.list_command)
cli.add_command(add.add)
cli.add_command(execute.execute)
cli.add_command(send_prompt.send_prompt)
cli.add_command(stop.stop)
cli.add_command(stdio.stdio)
cli.add_command(auto_continue.auto_continue)
cli.add_command(auto_continue.disable_auto_continue)
cli.add_command(hook.hook)
cli.add_command(view_prompt.view_prompt)
cli.add_command(deliver_queued_messages.deliver_queued_messages)
cli.add_command(continue_control.continue_control)
cli.add_command(project_tracker.project_tracker)
cli.add_command(send_reliable.send_reliable)
cli.add_command(workspace_monitor.workspace_monitor)
cli.add_command(history.history)
cli.add_command(history.clear_history)
cli.add_command(reset_system_prompt.reset_system_prompt)

if __name__ == "__main__":
    cli()