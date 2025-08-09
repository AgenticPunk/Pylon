"""Main CLI entry point for Pylon."""

import click
from pylon.commands import create, close, list, add, execute, send_prompt, stop, stdio, watch, hook

@click.group()
@click.version_option()
def cli():
    """Pylon - A modular CLI tool for managing development sessions with iTerm2."""
    pass

# Register commands
cli.add_command(create.create)
cli.add_command(close.close)
cli.add_command(list.list)
cli.add_command(add.add)
cli.add_command(execute.execute)
cli.add_command(send_prompt.send_prompt)
cli.add_command(stop.stop)
cli.add_command(stdio.stdio)
cli.add_command(watch.watch)
cli.add_command(watch.unwatch)
cli.add_command(hook.hook)

if __name__ == "__main__":
    cli()