"""iTerm2 manager for handling terminal operations."""

import iterm2
import math
import asyncio

class ITermManager:
    """Manages iTerm2 window and pane operations."""
    
    async def create_claude_session(self, connection, panes=3, layout='horizontal', 
                                   command='claude --dangerously-skip-permissions',
                                   fullscreen=True, working_dir=None, window_name=None, session_names=None, commands=None):
        """Create an iTerm2 window with multiple panes running the specified command."""
        app = await iterm2.async_get_app(connection)
        
        # Always create a new window
        window = await iterm2.Window.async_create(connection)
        
        # Set window title if provided
        if window_name:
            await window.async_set_title(window_name)
        
        # Set window size
        if fullscreen:
            await window.async_set_fullscreen(True)
        else:
            # Set a reasonable window size (80% of screen)
            # Get the window frame and adjust size
            frame = await window.async_get_frame()
            if frame:
                # Estimate screen size and set window to 80% of it
                # This is a reasonable default for most screens
                new_frame = iterm2.Frame(
                    origin=iterm2.Point(100, 100),  # Position from top-left
                    size=iterm2.Size(1400, 900)     # Good size for most screens
                )
                await window.async_set_frame(new_frame)
        
        # Get the current tab
        tab = window.current_tab
        
        # Get the first session
        sessions = [tab.current_session]
        
        # Create panes based on layout (only if more than 1 pane requested)
        if panes > 1:
            if layout == 'horizontal':
                await self._create_horizontal_panes(sessions[0], panes - 1, sessions)
            elif layout == 'vertical':
                await self._create_vertical_panes(sessions[0], panes - 1, sessions)
            elif layout == 'grid':
                await self._create_grid_panes(sessions[0], panes - 1, sessions)
        
        # Set working directory and run command in each pane
        pane_info = []
        for i, session in enumerate(sessions):
            # Set working directory if provided
            if working_dir:
                await session.async_send_text(f"cd {working_dir}\n")
                session_pwd = working_dir
            else:
                # Get current working directory
                import os
                session_pwd = os.getcwd()
            
            # Use per-pane command if provided, otherwise use default
            pane_command = commands[i] if commands and i < len(commands) else command
            await session.async_send_text(f"{pane_command}\n")
            
            # Collect pane information
            pane_info.append({
                "pane_id": session.session_id,
                "window_id": window.window_id,
                "tab_id": tab.tab_id,
                "index": i,
                "command": pane_command,
                "pwd": session_pwd
            })
        
        
        return {
            "window_id": window.window_id,
            "tab_id": tab.tab_id,
            "panes": pane_info
        }
    
    async def _create_horizontal_panes(self, base_session, count, sessions_list):
        """Create horizontal panes (side by side)."""
        current_session = base_session
        for _ in range(count):
            new_session = await current_session.async_split_pane(vertical=True)
            sessions_list.append(new_session)
            current_session = new_session
    
    async def _create_vertical_panes(self, base_session, count, sessions_list):
        """Create vertical panes (stacked)."""
        current_session = base_session
        for _ in range(count):
            new_session = await current_session.async_split_pane(vertical=False)
            sessions_list.append(new_session)
            current_session = new_session
    
    async def _create_grid_panes(self, base_session, count, sessions_list):
        """Create a grid layout of panes."""
        total_panes = count + 1
        cols = math.ceil(math.sqrt(total_panes))
        rows = math.ceil(total_panes / cols)
        
        # First, create all rows
        row_sessions = [base_session]
        for i in range(1, rows):
            # Split the first session of the previous row horizontally to create a new row
            new_row = await row_sessions[0].async_split_pane(vertical=False)
            row_sessions.append(new_row)
            sessions_list.append(new_row)
        
        # Then split each row into columns
        pane_count = len(sessions_list)
        for row_idx, row_session in enumerate(row_sessions):
            # Calculate how many columns this row should have
            start_idx = row_idx * cols
            panes_in_row = min(cols, total_panes - start_idx)
            
            # Skip the first column (already exists)
            current = row_session
            for col in range(1, panes_in_row):
                if pane_count < total_panes:
                    new_session = await current.async_split_pane(vertical=True)
                    sessions_list.append(new_session)
                    current = new_session
                    pane_count += 1
    
    async def close_pane(self, connection, pane_id):
        """Close a specific pane by its ID."""
        app = await iterm2.async_get_app(connection)
        
        # Search for the session with the given ID
        for window in app.windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    if session.session_id == pane_id:
                        await session.async_close()
                        return {"status": "closed", "pane_id": pane_id}
        
        raise ValueError(f"Pane with ID {pane_id} not found")
    
    async def get_all_active_sessions(self, connection):
        """Get all active iTerm2 sessions for syncing."""
        app = await iterm2.async_get_app(connection)
        active_sessions = []
        
        for window in app.windows:
            for tab in window.tabs:
                for session in tab.sessions:
                    active_sessions.append(session.session_id)
        
        return active_sessions
    
    async def update_session_names(self, connection, window_id, session_names_map):
        """Update session names for a window after creation."""
        # Small delay to ensure everything is initialized
        await asyncio.sleep(0.2)
        
        app = await iterm2.async_get_app(connection)
        
        # Find the window
        for window in app.windows:
            if window.window_id == window_id:
                # Get all sessions in the window
                for tab in window.tabs:
                    for session in tab.sessions:
                        # Check if we have a name for this session
                        if session.session_id in session_names_map:
                            name = session_names_map[session.session_id]
                            
                            # Set the session name
                            await session.async_set_name(name)
                            
                            # Set as user variable
                            await session.async_set_variable("user.pylon_alias", name)
                
                break
    
    async def send_prompt_to_panes(self, connection, pane_ids, prompt_text, session_type=None):
        """Send prompt text to multiple panes and trigger execution."""
        import asyncio
        app = await iterm2.async_get_app(connection)
        
        # Delay to ensure commands have started
        # Gemini needs longer delay for authentication
        if session_type == 'gemini':
            await asyncio.sleep(7)  # 6 seconds for auth + 1 second buffer
        else:
            await asyncio.sleep(1)
        
        for pane_id in pane_ids:
            # Find the session
            for window in app.terminal_windows:
                for tab in window.tabs:
                    for session in tab.sessions:
                        if session.session_id == pane_id:
                            # Send text instantly without character-by-character delays
                            await session.async_send_text(prompt_text)
                            
                            # Add delay based on prompt length before sending return
                            prompt_length = len(prompt_text)
                            if prompt_length > 5000:
                                await asyncio.sleep(0.5)  # Longer delay for very long prompts
                            elif prompt_length > 2000:
                                await asyncio.sleep(0.3)  # Medium delay for long prompts
                            elif prompt_length > 500:
                                await asyncio.sleep(0.2)  # Standard delay for medium prompts
                            else:
                                await asyncio.sleep(0.1)  # Short delay for short prompts
                            
                            # Send return key to execute
                            await session.async_send_text("\r")
                            
                            # For very long prompts, send extra return to ensure execution
                            if prompt_length > 3000:
                                await asyncio.sleep(0.2)
                                await session.async_send_text("\r")
                            break