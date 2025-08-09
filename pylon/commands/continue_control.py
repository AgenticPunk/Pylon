"""AI-controlled continuation commands for intelligent session management."""

import click
import json
import sys
import os
from pathlib import Path
from datetime import datetime
import iterm2
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.message_queue import message_queue


@click.group()
def continue_control():
    """Control auto-continue behavior for sessions."""
    pass


@continue_control.command(name='set-strategy')
@click.argument('alias')
@click.option('--strategy', type=click.Choice(['always', 'on-message', 'on-work', 'manual', 'orchestrator-controlled']), 
              default='orchestrator-controlled', help='Continuation strategy')
@click.option('--max-idle-minutes', type=float, default=5.0, help='Max minutes to wait idle before stopping')
@click.option('--require-work', is_flag=True, help='Only continue if there is work to do')
def set_strategy(alias, strategy, max_idle_minutes, require_work):
    """Set continuation strategy for a session.
    
    Strategies:
    - always: Never stop, always continue
    - on-message: Continue only when there are messages
    - on-work: Continue only when there is work assigned
    - manual: Only continue when explicitly told
    - orchestrator-controlled: Let orchestrator decide
    """
    async def run(connection):
        await sync_before_command(connection)
        db = DatabaseManager()
        
        # Check if session exists
        pane = db.get_pane_by_alias(alias)
        if not pane:
            raise ValueError(f"No active session found with alias: {alias}")
        
        # Get working directory
        working_dir = pane.get('pwd', os.getcwd())
        
        # Update continuation strategy file
        strategy_file = Path(working_dir) / '.pylon_continue_strategy'
        strategy_data = {
            'session': alias,
            'strategy': strategy,
            'max_idle_minutes': max_idle_minutes,
            'require_work': require_work,
            'updated_at': datetime.now().isoformat()
        }
        
        with open(strategy_file, 'w') as f:
            json.dump(strategy_data, f, indent=2)
        
        return {
            'status': 'success',
            'session': alias,
            'strategy': strategy
        }
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)


@continue_control.command(name='should-continue')
@click.argument('alias')
@click.option('--reason', help='Reason for checking (idle, message-received, work-complete)')
def should_continue(alias, reason):
    """Check if a session should continue based on its strategy.
    
    This command is meant to be called by AI agents to decide whether to continue.
    Returns a decision with reasoning.
    """
    try:
        # Get working directory from database
        db = DatabaseManager()
        pane = db.get_pane_by_alias(alias)
        if not pane:
            print(json.dumps({
                'decision': 'stop',
                'reason': 'Session not found'
            }))
            return
        
        working_dir = pane.get('pwd', os.getcwd())
        
        # Read strategy file
        strategy_file = Path(working_dir) / '.pylon_continue_strategy'
        if not strategy_file.exists():
            # Default strategy
            strategy_data = {'strategy': 'orchestrator-controlled'}
        else:
            with open(strategy_file, 'r') as f:
                strategy_data = json.load(f)
        
        strategy = strategy_data.get('strategy', 'orchestrator-controlled')
        max_idle_minutes = strategy_data.get('max_idle_minutes', 5.0)
        require_work = strategy_data.get('require_work', False)
        
        # Check message queue
        queue_size = message_queue.get_queue_size(alias)
        has_messages = queue_size > 0
        
        # Determine if should continue based on strategy
        decision = 'stop'
        decision_reason = ''
        
        if strategy == 'always':
            decision = 'continue'
            decision_reason = 'Strategy is set to always continue'
            
        elif strategy == 'on-message':
            if has_messages:
                decision = 'continue'
                decision_reason = f'Have {queue_size} queued messages'
            else:
                decision = 'stop'
                decision_reason = 'No messages in queue'
                
        elif strategy == 'on-work':
            # Check for work indicator (could be enhanced)
            if reason == 'work-complete':
                decision = 'stop'
                decision_reason = 'Work completed, no new work'
            elif has_messages:
                decision = 'continue'
                decision_reason = 'Messages might contain new work'
            else:
                decision = 'stop'
                decision_reason = 'No work available'
                
        elif strategy == 'manual':
            decision = 'stop'
            decision_reason = 'Manual mode - stopping unless explicitly continued'
            
        elif strategy == 'orchestrator-controlled':
            # Check if this is an orchestrator
            is_orchestrator = alias.endswith('_0')
            if is_orchestrator:
                # Orchestrators continue if they have messages
                if has_messages:
                    decision = 'continue'
                    decision_reason = f'Orchestrator has {queue_size} messages to process'
                else:
                    decision = 'continue'  # Orchestrators generally keep running
                    decision_reason = 'Orchestrator waiting for instructions'
            else:
                # Regular agents check with orchestrator
                if has_messages:
                    decision = 'continue'
                    decision_reason = f'Have {queue_size} messages from orchestrator'
                else:
                    decision = 'wait'
                    decision_reason = 'Waiting for orchestrator instructions'
        
        print(json.dumps({
            'decision': decision,
            'reason': decision_reason,
            'strategy': strategy,
            'has_messages': has_messages,
            'queue_size': queue_size
        }))
        
    except Exception as e:
        print(json.dumps({
            'decision': 'stop',
            'reason': f'Error: {str(e)}'
        }))


@continue_control.command(name='request-continue')
@click.argument('alias')
@click.option('--turns', type=int, default=1, help='Number of turns to continue')
@click.option('--reason', help='Reason for continuation request')
def request_continue(alias, turns, reason):
    """Request a session to continue for specified turns.
    
    This allows orchestrators or users to explicitly request continuation.
    """
    async def run(connection):
        await sync_before_command(connection)
        db = DatabaseManager()
        
        pane = db.get_pane_by_alias(alias)
        if not pane:
            raise ValueError(f"No active session found with alias: {alias}")
        
        working_dir = pane.get('pwd', os.getcwd())
        
        # Create continuation request file
        request_file = Path(working_dir) / '.pylon_continue_request'
        request_data = {
            'session': alias,
            'requested_turns': turns,
            'reason': reason or 'Explicit continuation request',
            'requested_at': datetime.now().isoformat()
        }
        
        with open(request_file, 'w') as f:
            json.dump(request_data, f, indent=2)
        
        # Also update the watch file if it exists
        watch_file = Path(working_dir) / '.pylon_watch'
        if watch_file.exists():
            with open(watch_file, 'r') as f:
                watch_data = json.load(f)
            
            # Reset turn count for the requested turns
            watch_data['max_turns'] = turns
            watch_data['current_turn_count'] = 0
            watch_data['continuation_reason'] = reason
            
            with open(watch_file, 'w') as f:
                json.dump(watch_data, f, indent=2)
        
        return {
            'status': 'success',
            'session': alias,
            'requested_turns': turns,
            'reason': reason
        }
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)


@continue_control.command(name='pause')
@click.argument('alias')
@click.option('--duration-minutes', type=float, help='Pause duration in minutes')
def pause(alias, duration_minutes):
    """Pause a session temporarily.
    
    The session will not auto-continue during the pause period.
    """
    async def run(connection):
        await sync_before_command(connection)
        db = DatabaseManager()
        
        pane = db.get_pane_by_alias(alias)
        if not pane:
            raise ValueError(f"No active session found with alias: {alias}")
        
        working_dir = pane.get('pwd', os.getcwd())
        
        # Create pause file
        pause_file = Path(working_dir) / '.pylon_pause'
        pause_data = {
            'session': alias,
            'paused_at': datetime.now().isoformat(),
            'resume_at': (datetime.now() + 
                         (datetime.timedelta(minutes=duration_minutes) 
                          if duration_minutes else datetime.timedelta(days=365))).isoformat()
        }
        
        with open(pause_file, 'w') as f:
            json.dump(pause_data, f, indent=2)
        
        return {
            'status': 'success',
            'session': alias,
            'paused': True,
            'duration_minutes': duration_minutes
        }
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)


@continue_control.command(name='resume')
@click.argument('alias')
def resume(alias):
    """Resume a paused session."""
    async def run(connection):
        await sync_before_command(connection)
        db = DatabaseManager()
        
        pane = db.get_pane_by_alias(alias)
        if not pane:
            raise ValueError(f"No active session found with alias: {alias}")
        
        working_dir = pane.get('pwd', os.getcwd())
        
        # Remove pause file
        pause_file = Path(working_dir) / '.pylon_pause'
        if pause_file.exists():
            pause_file.unlink()
        
        return {
            'status': 'success',
            'session': alias,
            'resumed': True
        }
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        print(json.dumps(result))
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)