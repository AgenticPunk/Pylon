"""Send prompt command for sending text to specific iTerm2 sessions."""

import click
import iterm2
import json
import sys
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command

async def send_prompt_to_session(connection, alias, prompt_text, no_enter=False):
    """Send prompt text to a specific session."""
    # Sync database before operation
    await sync_before_command(connection)
    
    db = DatabaseManager()
    app = await iterm2.async_get_app(connection)
    
    # Check if alias is a window or pane
    window_info = db.get_window_by_alias(alias)
    pane_info = db.get_pane_by_alias(alias)
    
    sessions_to_send = []
    is_gemini = False
    
    if window_info:
        # Get all panes in the window
        sessions = db.get_active_sessions()
        for window in sessions:
            if window['alias'] == alias:
                for pane in window['panes']:
                    sessions_to_send.append(pane['pane_id'])
                    # Check if it's a Gemini session
                    if pane.get('command', '').startswith('gemini'):
                        is_gemini = True
    elif pane_info:
        # Single pane
        sessions_to_send.append(pane_info['pane_id'])
        # Check if it's a Gemini session
        if pane_info.get('command', '').startswith('gemini'):
            is_gemini = True
    else:
        raise ValueError(f"No active session found with alias: {alias}")
    
    # Send prompt to each session
    sent_count = 0
    
    # For Gemini sessions, add a small delay to ensure the session is ready
    if is_gemini:
        import asyncio
        await asyncio.sleep(0.5)  # Small delay to ensure Gemini is ready to receive input
    
    for session_id in sessions_to_send:
        # Find the session in iTerm2
        for window in app.terminal_windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    if session.session_id == session_id:
                        if is_gemini:
                            # For Gemini, send text character by character with small delays
                            import asyncio
                            for char in prompt_text:
                                await session.async_send_text(char)
                                await asyncio.sleep(0.01)  # 10ms delay between characters
                            if not no_enter:
                                await asyncio.sleep(0.1)  # Small delay before enter
                                await session.async_send_text("\r")
                        else:
                            # For others, send text normally
                            await session.async_send_text(prompt_text)
                            if not no_enter:
                                await session.async_send_text("\r")
                        
                        sent_count += 1
                        break
    
    if sent_count == 0:
        raise ValueError(f"Could not find any active iTerm2 sessions for alias: {alias}")
    
    return {
        "sessions_sent": sent_count,
        "alias": alias
    }

@click.command()
@click.argument('alias')
@click.argument('prompt')
@click.option('--no-enter', is_flag=True, help='Do not send ENTER key after text')
def send_prompt(alias, prompt, no_enter):
    """Send prompt text to specific iTerm2 session(s).
    
    ALIAS can be a window alias (sends to all panes) or a specific pane alias.
    PROMPT is the text to send to the session(s).
    """
    # Handle multi-line prompts from command line
    # Replace literal \n with actual newlines
    prompt_text = prompt.replace('\\n', '\n')
    
    result = None
    async def run(connection):
        nonlocal result
        result = await send_prompt_to_session(connection, alias, prompt_text, no_enter)
    
    try:
        iterm2.run_until_complete(run)
        
        print(json.dumps({
            "status": "success",
            "message": f"Sent prompt to {result['sessions_sent']} session(s)",
            "data": result
        }))
    except ValueError as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
        sys.exit(1)
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": f"Failed to send prompt: {str(e)}"
        }))
        sys.exit(1)