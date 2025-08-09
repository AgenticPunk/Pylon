"""Synchronization utilities for Pylon."""

import iterm2
from pylon.utils.iterm_manager import ITermManager
from pylon.utils.db_manager import DatabaseManager

async def sync_before_command(connection):
    """Sync database with actual iTerm2 state before executing commands."""
    manager = ITermManager()
    db = DatabaseManager()
    
    # Get all active sessions from iTerm2
    active_session_ids = await manager.get_all_active_sessions(connection)
    
    # Update database
    db.sync_with_iterm(active_session_ids)
    
    return len(active_session_ids)

def create_sync_wrapper(async_func):
    """Decorator to sync before executing a command."""
    async def wrapper(connection, *args, **kwargs):
        # Sync first
        await sync_before_command(connection)
        # Then execute the original function
        return await async_func(connection, *args, **kwargs)
    return wrapper