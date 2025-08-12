"""Main CLI entry point for Pylon."""

import click
from pylon.commands import create, close, list, add, execute, send_prompt, stop, stdio, auto_continue, hook, view_prompt, deliver_queued_messages, continue_control, project_tracker, send_reliable, workspace_monitor, history

@click.group()
@click.version_option()
def cli():
    """Pylon - A modular CLI tool for managing development sessions with iTerm2."""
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

if __name__ == "__main__":
    cli()