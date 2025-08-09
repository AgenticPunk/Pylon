"""Reliable prompt sending for very long messages."""

import click
import json
import sys
import asyncio
import iterm2
from pylon.utils.db_manager import DatabaseManager
from pylon.utils.sync import sync_before_command


async def send_reliable_prompt(connection, alias, prompt_text, chunk_size=1500):
    """Send a prompt reliably, breaking into chunks if needed.
    
    Args:
        connection: iTerm2 connection
        alias: Session alias
        prompt_text: Text to send
        chunk_size: Maximum size per chunk
    """
    await sync_before_command(connection)
    
    db = DatabaseManager()
    app = await iterm2.async_get_app(connection)
    
    # Get session info
    pane_info = db.get_pane_by_alias(alias)
    if not pane_info:
        raise ValueError(f"No active session found with alias: {alias}")
    
    session_id = pane_info['pane_id']
    is_claude_code = 'claude' in pane_info.get('command', '')
    
    # Find the iTerm2 session
    target_session = None
    for window in app.terminal_windows:
        for tab in window.tabs:
            for session in tab.sessions:
                if session.session_id == session_id:
                    target_session = session
                    break
    
    if not target_session:
        raise ValueError(f"Could not find iTerm2 session for {alias}")
    
    # Split message into chunks if too long
    if len(prompt_text) > chunk_size:
        chunks = []
        lines = prompt_text.split('\n')
        current_chunk = []
        current_size = 0
        
        for line in lines:
            line_size = len(line) + 1  # +1 for newline
            if current_size + line_size > chunk_size and current_chunk:
                # Save current chunk
                chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_size = line_size
            else:
                current_chunk.append(line)
                current_size += line_size
        
        # Add remaining chunk
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        # Send each chunk
        for i, chunk in enumerate(chunks):
            # Add chunk header for context
            if len(chunks) > 1:
                chunk_header = f"[Part {i+1}/{len(chunks)}]\n"
                chunk = chunk_header + chunk
            
            # Send the chunk
            if is_claude_code:
                # Character by character for Claude Code
                for char in chunk:
                    await target_session.async_send_text(char)
                    await asyncio.sleep(0.003)
                
                # Send return key for this chunk
                await asyncio.sleep(0.3)
                await target_session.async_send_text("\r")
                
                # Wait between chunks
                if i < len(chunks) - 1:
                    await asyncio.sleep(2.0)  # 2 second pause between chunks
            else:
                await target_session.async_send_text(chunk)
                await target_session.async_send_text("\r")
                if i < len(chunks) - 1:
                    await asyncio.sleep(1.0)
        
        return len(chunks)
    else:
        # Send as single message
        if is_claude_code:
            for char in prompt_text:
                await target_session.async_send_text(char)
                await asyncio.sleep(0.004)
            await asyncio.sleep(0.3)
            await target_session.async_send_text("\r")
        else:
            await target_session.async_send_text(prompt_text)
            await target_session.async_send_text("\r")
        
        return 1


@click.command()
@click.argument('alias')
@click.argument('prompt')
@click.option('--chunk-size', type=int, default=1500, help='Maximum characters per chunk')
@click.option('--file', type=click.Path(exists=True), help='Read prompt from file')
def send_reliable(alias, prompt, chunk_size, file):
    """Send prompt reliably to a session, handling very long messages.
    
    This command breaks long prompts into chunks and ensures each
    chunk is properly sent with return key, preventing issues with
    very long prompts not executing.
    """
    # Read from file if specified
    if file:
        with open(file, 'r') as f:
            prompt_text = f.read()
    else:
        prompt_text = prompt.replace('\\n', '\n')
    
    async def run(connection):
        return await send_reliable_prompt(connection, alias, prompt_text, chunk_size)
    
    try:
        result = None
        async def run_wrapper(connection):
            nonlocal result
            result = await run(connection)
        
        iterm2.run_until_complete(run_wrapper)
        
        print(json.dumps({
            'status': 'success',
            'message': f'Sent prompt in {result} chunk(s)',
            'alias': alias,
            'prompt_length': len(prompt_text),
            'chunks': result
        }))
    except Exception as e:
        print(json.dumps({
            'status': 'error',
            'message': str(e)
        }))
        sys.exit(1)