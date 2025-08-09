# Technical Documentation: Background CLI Automation in iTerm2

## 1. Objective

To implement a system that can programmatically send text commands to a specific iTerm2 terminal session and trigger their execution in the background, without requiring the iTerm2 window to be active or in focus. This is particularly crucial for automating interactions with CLI applications that feature multi-line input fields, where a simple newline character (`\n`) is insufficient to trigger command execution.

## 2. Core Requirement

The system must be able to:
1.  Identify and connect to a specific, pre-existing iTerm2 session (window or pane).
2.  Send a block of text (potentially multi-line) to this session.
3.  Simulate the "Enter" or "Return" key press to trigger the execution of the entered text.
4.  Perform all of these actions silently in the background, allowing the user to continue working on other applications without interruption.

## 3. Technical Solution with iTerm2 Python API

The iTerm2 Python API provides the necessary tools to achieve this functionality with precision. The solution relies on two key API methods within the `iterm2.Session` class:

- `session.async_send_text(text: str)`
- `session.async_send_key(keycode: iterm2.Keycode)`

### 3.1. `async_send_text()`

This asynchronous method is used to "paste" or type a string of text into the specified terminal session.

- **Usage**: It sends character data directly to the session's input buffer.
- **Behavior**: If the string contains newline characters (`\n`), they will be interpreted as line breaks within the input field, not as an execution trigger. This is the desired behavior for populating multi-line text boxes.
- **Context**: This operation is performed via a direct RPC connection to the iTerm2 application and does not rely on system-level clipboard or keyboard simulation, thus it works perfectly in the background.

### 3.2. `async_send_key()`

This is the critical method for triggering execution. It simulates a specific key press event, rather than just sending character data.

- **Usage**: It takes an `iterm2.Keycode` enumeration member as its argument.
- **Keycode for Execution**: To simulate the "Enter" key, `iterm2.Keycode.RETURN` should be used. This is the standard keycode that most terminal applications listen for to process a command or submit a form.
- **Advantage**: Unlike sending a `\n` character, sending `iterm2.Keycode.RETURN` is a discrete event that unambiguously signals "end of input" to the running CLI application.

## 4. Implementation Workflow

The automation script will follow these steps:

1.  **Establish Connection**: The script starts by connecting to the running iTerm2 application using `iterm2.Connection()`.
2.  **Target a Session**: The script must identify the correct session to interact with. This can be done by:
    - Iterating through `app.terminal_windows` and their tabs/sessions.
    - Using a pre-stored `session_id` (managed by a tool like Pylon) to find the exact session object.
3.  **Send Text**: The script calls `await session.async_send_text(my_command_string)` to input the desired command or text into the targeted session.
4.  **Trigger Execution**: Immediately following the text input, the script calls `await session.async_send_key(iterm2.Keycode.RETURN)` to simulate the Enter key press, causing the CLI application to process the input.
5.  **Background Operation**: The entire process runs within the script's execution context. As it communicates directly with the iTerm2 application backend, it does not need the iTerm2 window to be focused. The user can be actively using any other desktop application while the script runs.

## 5. Example Code Snippet

```python
#!/usr/bin/env python3
import iterm2
import asyncio

# The multi-line text to be sent to the CLI application
MULTI_LINE_INPUT = """claude ask "how to write a python function
that lists all files in a directory?"""

async def main(connection):
    app = await iterm2.async_get_app(connection)
    
    # In a real application, we would have a more robust way
    # to select the target session, e.g., from Pylon's database.
    session = app.current_terminal_window.current_tab.current_session

    if session:
        print(f"Targeting session {session.session_id} for background execution.")

        # Step 1: Send the text content to the session
        await session.async_send_text(MULTI_LINE_INPUT)

        # Step 2: Simulate the 'Return' key to execute the command
        await session.async_send_key(iterm2.Keycode.RETURN)

        print("Command sent and execution triggered in the background.")
    else:
        print("No active iTerm2 session found.")

# Run the script
iterm2.run_until_complete(main)
```

## 6. Conclusion

The combination of `async_send_text()` and `async_send_key()` from the iTerm2 Python API provides a robust and reliable mechanism for automating CLI interactions in the background. This approach correctly handles complex inputs (like multi-line text) and is the recommended technical path for implementing the desired feature.
