"""Send prompt command for sending text to specific iTerm2 sessions."""

import click
import iterm2
import json
import sys
import asyncio
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command
from pylon.utils.session_monitor import session_monitor
from pylon.utils.message_queue import message_queue
from pylon.utils.communication_history import communication_history

def normalize_address(alias, db):
    """Normalize any alias format to the new standard: alias@workspace format.
    
    Args:
        alias: Any format of alias (alias@workspace, human, technical, or unified)
        db: DatabaseManager instance
        
    Returns:
        Normalized address in format: alias@workspace
    """
    import re
    
    # If already in new format alias@workspace, validate and return
    if '@' in alias:
        agent_alias, workspace = alias.split('@', 1)
        # Validate that this address exists
        pane_info = db.get_pane_by_alias(alias)
        if pane_info:
            return alias
        else:
            # Try to find the correct format
            return f"{agent_alias}@{workspace}"
    
    # Legacy: If already in unified format human-alias(technical), extract parts
    unified_match = re.match(r'^(.+)\((.+)\)$', alias)
    if unified_match:
        human_part = unified_match.group(1)
        technical_part = unified_match.group(2)
        # Extract workspace from technical alias
        workspace_match = re.match(r'^(.+?)_\d+$', technical_part)
        if workspace_match:
            workspace = workspace_match.group(1)
            return f"{human_part}@{workspace}"
    
    # Try to find the pane info for legacy aliases
    pane_info = db.get_pane_by_alias(alias)
    if pane_info:
        human_alias = pane_info.get('human_alias', '')
        technical_alias = pane_info.get('alias', alias)
        
        # Extract workspace from technical alias
        workspace_match = re.match(r'^(.+?)_\d+$', technical_alias)
        if workspace_match:
            workspace = workspace_match.group(1)
            
            # Build new format
            if human_alias:
                return f"{human_alias}@{workspace}"
            elif technical_alias.endswith('_0'):
                return f"orchestrator@{workspace}"
            else:
                # Extract index for meaningful default naming
                match = re.search(r'_(\d+)$', technical_alias)
                if match:
                    index = int(match.group(1))
                    # Default roles that make sense
                    default_roles = ['backend-dev', 'frontend-dev', 'database-engineer', 
                                   'test-engineer', 'devops-engineer', 'api-developer',
                                   'ui-designer', 'integration-dev']
                    role_index = (index - 1) % len(default_roles) if index > 0 else 0
                    return f"{default_roles[role_index]}@{workspace}"
                return f"specialist@{workspace}"
    
    # If not found in DB, return original (but this shouldn't happen)
    return alias

async def send_prompt_to_session(connection, alias, prompt_text, no_enter=False, force=False, sender=None):
    """Send prompt text to a specific session with smart queueing.
    
    Args:
        connection: iTerm2 connection
        alias: Session alias to send to (supports format: human-alias(agent-id))
        prompt_text: Text to send
        no_enter: If True, don't send carriage return
        force: If True, bypass queue and send immediately
        sender: Optional sender identifier
    """
    try:
        # Skip sync for faster execution - we'll work with cached data
        db = DatabaseManager()
        app = await iterm2.async_get_app(connection)
        
        # Parse unified address format: human-alias(agent-id)
        import re
        unified_match = re.match(r'^(.+)\((.+)\)$', alias)
        if unified_match:
            # Extract human alias and agent ID
            human_alias_part = unified_match.group(1)
            agent_id_part = unified_match.group(2)
            # Try agent ID first (more reliable)
            alias = agent_id_part
        
        # Check if alias is a window or pane
        window_info = db.get_window_by_alias(alias)
        pane_info = db.get_pane_by_alias(alias)
    except Exception as e:
        raise ValueError(f"Failed to initialize session lookup: {str(e)}")
    
    sessions_to_send = []
    is_gemini = False
    is_claude_code = False
    
    if window_info:
        # Message sent to workspace - route to orchestrator automatically
        # Find the orchestrator (first pane, index 0)
        sessions = db.get_active_sessions()
        orchestrator_found = False
        for window in sessions:
            if window['alias'] == alias:
                # Look for the orchestrator pane (should be _0)
                for pane in window['panes']:
                    if pane['alias'] == f"{alias}_0":
                        # Route to orchestrator only
                        sessions_to_send.append(pane['pane_id'])
                        orchestrator_found = True
                        # Check if it's a Gemini session
                        if pane.get('command', '').startswith('gemini'):
                            is_gemini = True
                        # Check if it's a Claude Code session
                        elif 'claude' in pane.get('command', ''):
                            is_claude_code = True
                        break
                
                # If no orchestrator found, fall back to first pane
                if not orchestrator_found and window['panes']:
                    first_pane = window['panes'][0]
                    sessions_to_send.append(first_pane['pane_id'])
                    if first_pane.get('command', '').startswith('gemini'):
                        is_gemini = True
                    elif 'claude' in first_pane.get('command', ''):
                        is_claude_code = True
    elif pane_info:
        # Single pane
        sessions_to_send.append(pane_info['pane_id'])
        # Check if it's a Gemini session
        if pane_info.get('command', '').startswith('gemini'):
            is_gemini = True
        # Check if it's a Claude Code session
        elif 'claude' in pane_info.get('command', ''):
            is_claude_code = True
    else:
        # Provide more helpful error message
        active_sessions = db.get_active_sessions()
        available_aliases = []
        for session in active_sessions:
            available_aliases.append(f"Window: {session['alias']}")
            for pane in session.get('panes', []):
                # Show both technical and human aliases
                human_alias = pane.get('human_alias', '')
                role_desc = pane.get('role_description', '')
                if human_alias:
                    available_aliases.append(f"  {pane['alias']} ({human_alias}) - {role_desc}")
                else:
                    available_aliases.append(f"  {pane['alias']}")
        
        error_msg = f"No active session found with alias: {alias}"
        if available_aliases:
            error_msg += f"\n\nAvailable aliases:\n" + "\n".join(available_aliases)
            error_msg += "\n\nYou can use either technical aliases (workspace_1) or human aliases (backend-developer)"
        else:
            error_msg += "\n\nNo active sessions found. Please create a session first."
        raise ValueError(error_msg)
    
    # Check for completion reporting protocol
    if "TASK_COMPLETE:" in prompt_text:
        # Extract summary from completion report
        summary_start = prompt_text.find("TASK_COMPLETE:") + len("TASK_COMPLETE:")
        summary = prompt_text[summary_start:].strip()
        
        # Mark the sender as idle (completed their task)
        if sender and sender != 'user':
            session_monitor.update_session_state(sender, 'idle')
            # This will automatically trigger workspace completion check
    
    # Send prompt to each session
    sent_count = 0
    queued_count = 0
    
    # Format message with sender information if provided
    if sender and (is_claude_code or is_gemini):
        # Normalize sender and recipient to unified format
        normalized_sender = normalize_address(sender, db)
        
        # Get the actual recipient's normalized address
        # First, try to find who we're actually sending to
        recipient_normalized = alias  # Default
        if sessions_to_send and len(sessions_to_send) > 0:
            # Find the actual recipient from the session
            for s in db.get_active_sessions():
                for p in s.get('panes', []):
                    if p.get('pane_id') == sessions_to_send[0]:
                        recipient_normalized = normalize_address(p.get('alias', alias), db)
                        break
        else:
            recipient_normalized = normalize_address(alias, db)
        
        # Create email-like format with normalized addresses
        formatted_message = f"""[MESSAGE]
From: {normalized_sender}
To: {recipient_normalized}
---
{prompt_text}
---"""
    else:
        formatted_message = prompt_text
    
    # Skip initial delay for faster response
    # The delay is not needed when sending between agents
    
    for session_id in sessions_to_send:
        # Check if we should queue the message (unless forced)
        target_alias = None
        for s in db.get_active_sessions():
            for p in s.get('panes', []):
                if p['pane_id'] == session_id:
                    target_alias = p['alias']
                    break
        
        if not force and target_alias:
            # Check session state
            state = message_queue.get_session_state(target_alias)
            if state == 'busy':
                # Queue the message with sender info
                message_queue.queue_message(
                    target_alias, 
                    formatted_message,
                    sender=sender if sender else alias  # Track who's sending
                )
                queued_count += 1
                
                # Record queued message in history
                communication_history.record_message(
                    sender=sender if sender else 'user',
                    recipient=target_alias,
                    message=prompt_text,  # Use original message, not formatted
                    message_type='queued',
                    status='queued',
                    metadata={'force': force, 'no_enter': no_enter}
                )
                continue
        
        # Mark target as busy when sending
        if target_alias:
            session_monitor.update_session_state(target_alias, 'busy')
        
        # Find the session in iTerm2
        for window in app.terminal_windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    if session.session_id == session_id:
                        try:
                            if is_gemini or is_claude_code:
                                message_length = len(formatted_message)
                                
                                # For Claude Code, we need to handle multi-line messages carefully
                                if is_claude_code:
                                    # Send the message
                                    await session.async_send_text(formatted_message)
                                    
                                    # CRITICAL: Wait for Claude Code to process the pasted text
                                    # Claude Code needs time to receive and display long messages
                                    if message_length > 2000:
                                        await asyncio.sleep(1.0)  # 1 second for very long messages
                                    elif message_length > 500:
                                        await asyncio.sleep(0.5)  # 0.5 second for medium messages
                                    else:
                                        await asyncio.sleep(0.3)  # 0.3 second for short messages
                                    
                                    # Now send the return key to submit
                                    if not no_enter:
                                        await session.async_send_text("\r")
                                        
                                        # For extra long messages, send another return after a delay
                                        if message_length > 3000:
                                            await asyncio.sleep(0.5)
                                            await session.async_send_text("\r")
                                            
                                elif is_gemini:
                                    # Gemini can handle faster submission
                                    await session.async_send_text(formatted_message)
                                    if not no_enter:
                                        await asyncio.sleep(0.1)
                                        await session.async_send_text("\r")
                            else:
                                # For others, send text normally
                                await session.async_send_text(formatted_message)
                                if not no_enter:
                                    await session.async_send_text("\r")
                        except Exception as e:
                            raise ValueError(f"Failed to send text to session {session_id}: {str(e)}")
                        
                        sent_count += 1
                        
                        # Record sent message in history
                        communication_history.record_message(
                            sender=sender if sender else 'user',
                            recipient=target_alias if target_alias else alias,
                            message=prompt_text,  # Use original message, not formatted
                            message_type='direct',
                            status='sent',
                            metadata={'force': force, 'no_enter': no_enter}
                        )
                        break
    
    if sent_count == 0 and queued_count == 0:
        raise ValueError(f"Could not find any active iTerm2 sessions for alias: {alias}")
    
    return {
        "sessions_sent": sent_count,
        "sessions_queued": queued_count,
        "alias": alias,
        "status": "queued" if queued_count > 0 else "sent"
    }

@click.command()
@click.argument('alias')
@click.argument('prompt')
@click.option('--no-enter', is_flag=True, help='Do not send ENTER key after text')
@click.option('--force', is_flag=True, help='Force send even if session is busy (bypass queue)')
@click.option('--from', 'sender', help='Specify sender name for message header')
@click.option('--to', 'recipients', help='Comma-separated list of recipients (overrides ALIAS argument)')
def send_prompt(alias, prompt, no_enter, force, sender, recipients):
    """Send prompt text to specific iTerm2 session(s) with smart queueing.
    
    ALIAS can be a window alias (sends to all panes) or a specific pane alias.
    PROMPT is the text to send to the session(s).
    
    Use --to for multiple recipients: --to "orchestrator,backend-developer,frontend-developer"
    
    Messages to busy sessions are automatically queued unless --force is used.
    
    When --from is specified, messages are formatted with email-like headers
    showing From/To information for better context awareness.
    """
    # Handle multi-line prompts from command line
    # Replace literal \n with actual newlines
    prompt_text = prompt.replace('\\n', '\n')
    
    # Parse sender information from message content if it starts with "from:"
    # This handles orchestrator messages that include sender info
    prompt_lines = prompt_text.split('\n', 1)
    if prompt_lines[0].strip().lower().startswith('from:'):
        # Extract sender from first line
        from_line = prompt_lines[0].strip()
        # Handle both "from:" and "From:" cases
        colon_index = from_line.lower().index('from:') + 5
        sender_info = from_line[colon_index:].strip()
        
        # Parse out the actual sender name and the rest of the message
        # Look for unified format: "orchestrator(workspace_0)" or old format or plain names
        import re
        if ' - ' in sender_info:
            parts = sender_info.split(' - ', 1)
            sender_part = parts[0]
            message_continuation = parts[1] if len(parts) > 1 else ''
            
            # Parse unified format or plain name
            unified_match = re.match(r'^(.+)\((.+)\)$', sender_part.strip())
            if unified_match:
                # Unified format: use technical ID for reliability
                actual_sender = unified_match.group(2)
            elif ' (' in sender_part:
                # Old format
                actual_sender = sender_part.split(' (')[0].strip()
            else:
                # Plain name
                actual_sender = sender_part.strip()
        else:
            # No dash separator, just extract sender
            unified_match = re.match(r'^(.+)\((.+)\)$', sender_info.strip())
            if unified_match:
                actual_sender = unified_match.group(2)
            elif ' (' in sender_info:
                actual_sender = sender_info.split(' (')[0].strip()
            else:
                actual_sender = sender_info.strip()
            message_continuation = ''
        
        # Use the extracted sender if no sender was explicitly provided
        if not sender or sender == 'user':
            sender = actual_sender
        
        # Reconstruct the message without the "from:" line
        if message_continuation:
            # If we extracted message continuation from the sender line, use it
            if len(prompt_lines) > 1:
                prompt_text = message_continuation + '\n' + prompt_lines[1]
            else:
                prompt_text = message_continuation
        elif len(prompt_lines) > 1:
            # No continuation from sender line, just use the rest
            prompt_text = prompt_lines[1]
        else:
            prompt_text = ''
    
    # If no sender specified, try to detect from environment or use 'user'
    if not sender:
        import os
        # Check if we're being called from a Pylon session
        sender = os.environ.get('PYLON_SESSION_NAME', 'user')
    
    # Determine recipients
    target_aliases = []
    if recipients:
        # Parse comma-separated recipients
        target_aliases = [r.strip() for r in recipients.split(',') if r.strip()]
    else:
        # Use the single alias argument
        target_aliases = [alias]
    
    # Send to all recipients
    all_results = []
    total_sent = 0
    total_queued = 0
    failed_recipients = []
    
    async def run_multi(connection):
        nonlocal all_results, total_sent, total_queued, failed_recipients
        
        for target_alias in target_aliases:
            try:
                result = await send_prompt_to_session(connection, target_alias, prompt_text, no_enter, force, sender)
                all_results.append({
                    'recipient': target_alias,
                    'status': 'success',
                    'sent': result['sessions_sent'],
                    'queued': result['sessions_queued']
                })
                total_sent += result['sessions_sent']
                total_queued += result['sessions_queued']
            except ValueError as e:
                all_results.append({
                    'recipient': target_alias,
                    'status': 'error',
                    'error': str(e)
                })
                failed_recipients.append(target_alias)
    
    try:
        # Try to set a timeout for the async operation
        timeout_set = False
        try:
            import signal
            
            def timeout_handler(signum, frame):
                print(json.dumps({
                    "status": "error",
                    "message": "Timeout: send-prompt command took too long to complete"
                }))
                sys.exit(1)
            
            # Set a 10-second timeout for multiple recipients
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(10)
            timeout_set = True
        except (ImportError, AttributeError, ValueError):
            # Signal handling might not work on some platforms
            pass
        
        try:
            iterm2.run_until_complete(run_multi)
        finally:
            # Cancel the alarm if it was set
            if timeout_set:
                try:
                    signal.alarm(0)
                except:
                    pass
        
        # Format output based on results
        if len(target_aliases) == 1:
            # Single recipient - original format
            if failed_recipients:
                print(json.dumps({
                    "status": "error",
                    "message": all_results[0]['error']
                }))
                sys.exit(1)
            else:
                print(json.dumps({
                    "status": "success",
                    "message": f"Sent prompt to {total_sent} session(s)",
                    "data": {
                        "sessions_sent": total_sent,
                        "sessions_queued": total_queued,
                        "alias": target_aliases[0],
                        "status": "queued" if total_queued > 0 else "sent"
                    }
                }))
        else:
            # Multiple recipients - detailed format
            status = "partial" if failed_recipients else "success"
            print(json.dumps({
                "status": status,
                "message": f"Sent to {len(target_aliases) - len(failed_recipients)}/{len(target_aliases)} recipients",
                "summary": {
                    "total_recipients": len(target_aliases),
                    "successful": len(target_aliases) - len(failed_recipients),
                    "failed": len(failed_recipients),
                    "sessions_sent": total_sent,
                    "sessions_queued": total_queued
                },
                "details": all_results
            }))
            if failed_recipients:
                sys.exit(1)
                
    except ValueError as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)
    except Exception as e:
        error_data = {
            "status": "error",
            "message": f"Failed to send prompt: {str(e)}"
        }
        # Skip traceback in Python 3.13 due to recursion issue
        if sys.version_info[:2] != (3, 13):
            import traceback
            error_data["traceback"] = traceback.format_exc()
        print(json.dumps(error_data, indent=2))
        sys.exit(1)