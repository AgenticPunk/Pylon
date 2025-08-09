"""Deliver queued messages to idle agents, especially orchestrators."""

import click
import json
import sys
import asyncio
import iterm2
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.message_queue import message_queue


async def check_and_deliver_messages(connection):
    """Check for idle agents with queued messages and deliver them."""
    await sync_before_command(connection)
    
    db = DatabaseManager()
    app = await iterm2.async_get_app(connection)
    
    delivered_count = 0
    
    # Get all active sessions
    sessions = db.get_active_sessions()
    
    for window in sessions:
        for pane in window.get('panes', []):
            alias = pane['alias']
            pane_id = pane['pane_id']
            
            # Check if this session has auto-continue enabled
            auto_continue_status = db.get_auto_continue_status(alias)
            if not auto_continue_status or not auto_continue_status.get('enabled'):
                continue
            
            # Check if session is idle and has queued messages
            state = message_queue.get_session_state(alias)
            queue_size = message_queue.get_queue_size(alias)
            
            if state != 'busy' and queue_size > 0:
                # Prepare batched messages
                batched_message = message_queue.prepare_batch_delivery(alias)
                
                if batched_message:
                    # Find the iTerm2 session and deliver messages
                    for window in app.terminal_windows:
                        for tab in window.tabs:
                            for session in tab.sessions:
                                if session.session_id == pane_id:
                                    # Check if it's a Claude Code session
                                    is_claude_code = 'claude' in pane.get('command', '')
                                    
                                    if is_claude_code:
                                        # Send character by character for Claude Code
                                        for char in batched_message:
                                            await session.async_send_text(char)
                                            await asyncio.sleep(0.005)  # 5ms delay
                                        await asyncio.sleep(0.05)
                                        await session.async_send_text("\r")
                                    else:
                                        # Send normally for other sessions
                                        await session.async_send_text(batched_message)
                                        await session.async_send_text("\r")
                                    
                                    delivered_count += 1
                                    
                                    # Mark session as busy after delivering
                                    message_queue.set_session_state(alias, 'busy')
                                    break
    
    return delivered_count


@click.command()
@click.option('--continuous', is_flag=True, help='Run continuously, checking every few seconds')
def deliver_queued_messages(continuous):
    """Deliver queued messages to idle agents with auto-continue enabled.
    
    This command checks for agents that:
    1. Have auto-continue enabled
    2. Are currently idle
    3. Have messages in their queue
    
    It then delivers all queued messages to them.
    """
    
    async def run_once(connection):
        try:
            count = await check_and_deliver_messages(connection)
            return {
                'delivered_to': count,
                'status': 'success'
            }
        except Exception as e:
            return {
                'status': 'error',
                'message': str(e)
            }
    
    async def run_continuous(connection):
        while True:
            try:
                await check_and_deliver_messages(connection)
                await asyncio.sleep(2)  # Check every 2 seconds
            except Exception as e:
                print(json.dumps({
                    'status': 'error',
                    'message': str(e)
                }))
                break
    
    if continuous:
        # Run continuously
        try:
            iterm2.run_until_complete(run_continuous)
        except KeyboardInterrupt:
            print(json.dumps({
                'status': 'stopped',
                'message': 'Continuous delivery stopped'
            }))
    else:
        # Run once
        result = None
        async def run(connection):
            nonlocal result
            result = await run_once(connection)
        
        try:
            iterm2.run_until_complete(run)
            print(json.dumps(result))
        except Exception as e:
            print(json.dumps({
                'status': 'error',
                'message': str(e)
            }))
            sys.exit(1)