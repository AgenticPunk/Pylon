# Watch Feature for Claude Code Sessions

The watch feature enables automatic continuation of Claude Code sessions when they enter an idle state. This is particularly useful for long-running tasks where Claude might pause and wait for input.

## How It Works

1. **Project-Specific Hooks**: When watch is enabled, pylon creates a `.claude/settings.local.json` file in your project directory with hooks that detect when Claude enters the idle state.

2. **Watch File**: A `.pylon_watch` file is created in the working directory to indicate watch status. This provides a simple, reliable way for the hook to check if watching is enabled.

3. **Automatic Continuation**: When Claude stops, the hook checks the `.pylon_watch` file. If watch is enabled, it returns `{"decision": "block", "reason": "continue"}` to keep Claude running infinitely.

## Usage

### Creating a Watched Session

When creating a new window with Claude Code sessions, use the `--watch` flag:

```bash
# Infinite watch mode
pylon create my_project --claude-code --panes 2 --watch

# Limited to 10 turns
pylon create my_project --claude-code --panes 2 --watch --max-turns 10

# Limited to 2.5 hours
pylon create my_project --claude-code --panes 2 --watch --max-hours 2.5

# Combined limits (stops when either limit is reached)
pylon create my_project --claude-code --panes 2 --watch --max-turns 50 --max-hours 1
```

### Adding a Watched Pane

When adding a new Claude Code pane to an existing window:

```bash
# Infinite watch mode
pylon add agent_0 --claude-code --watch

# Limited to 5 turns
pylon add agent_0 --claude-code --watch --max-turns 5

# Limited to 30 minutes
pylon add agent_0 --claude-code --watch --max-hours 0.5
```

### Enabling Watch on Existing Sessions

Use the `pylon watch` command:

```bash
# Infinite watch mode
pylon watch agent_0_1

# Limited to 20 turns
pylon watch agent_0_1 --max-turns 20

# Limited to 24 hours
pylon watch agent_0_1 --max-hours 24

# Combined limits
pylon watch agent_0_1 --max-turns 100 --max-hours 8
```

### Disabling Watch

Use the `pylon unwatch` command:

```bash
pylon unwatch agent_0_1
```

### Checking Watch Status

Use `pylon list` to see all sessions and their watch status:

```bash
pylon list
```

The output will show `"watch_enabled": true` for watched sessions.

## Configuration

The watch feature automatically configures Claude Code hooks in your project directory:
- Creates `.claude/settings.local.json` in the working directory
- Adds a Stop hook that calls `pylon hook claude-stop`
- Creates `.pylon_watch` file to track watch status
- Both files are project-specific and should not be committed to version control

Example settings structure:
```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "pylon hook claude-stop"
          }
        ]
      }
    ]
  }
}
```

Example `.pylon_watch` file:
```json
{
  "enabled": true,
  "max_turns": 10,
  "current_turn_count": 3,
  "max_hours": 2.5,
  "watch_start_time": "2024-08-04T10:30:00.123456",
  "created_at": "2024-08-04T10:30:00.123456"
}
```

## Technical Details

### Database Schema

The `panes` table includes:
- `watch_enabled`: Boolean flag indicating if watch is active
- `max_turns`: Maximum number of turns (0 for infinite)
- `current_turn_count`: Current turn count
- `max_hours`: Maximum hours to run (0 for infinite, supports decimals)
- `watch_start_time`: Timestamp when watch was enabled
- `last_activity`: Timestamp of last activity updated on each continue

### Hook Communication Flow

1. Claude Code enters idle state and triggers Stop event
2. Hook receives session information including working directory
3. Hook checks for `.pylon_watch` file in the working directory
4. If file exists and `enabled` is true, hook returns decision to block
5. Claude Code continues running automatically with reason "continue"

### Stdio Commands

Internal commands for hook communication:
- `pylon stdio check-watch <session_id>` - Returns watch status
- `pylon stdio update-activity <session_id>` - Updates last activity timestamp

### Safety Features

- Prevents infinite loops by checking `stop_hook_active` flag
- Only applies to Claude Code sessions (not Gemini or custom commands)
- Hooks are configured per-project in the working directory
- Uses simple file-based checking for reliability
- Errors in hook execution don't block Claude from stopping normally
- Watch status is stored both in SQLite database and `.pylon_watch` file for redundancy

### Hook Command

The `pylon hook claude-stop` command handles Claude Code Stop events:
- Reads JSON input from stdin (provided by Claude Code)
- Checks for `.pylon_watch` file in the working directory
- Tracks turn count and respects max_turns limit
- Returns `{"decision": "block", "reason": "continue"}` if watch is enabled and under limit
- Logs debug information to `~/.pylon/hook_debug.log`

### Limits and Counting

#### Turn Counting
- Turn count increments each time Claude stops and continues
- When `max_turns` is set to 0 (default), watch mode runs infinitely
- When `max_turns` > 0, watch stops after reaching the limit
- Turn count resets when re-enabling watch

#### Time Limiting
- Time is tracked from when watch is enabled (`watch_start_time`)
- When `max_hours` is set to 0 (default), watch mode runs infinitely
- When `max_hours` > 0, watch stops after the specified hours elapse
- Supports decimal values (e.g., 0.5 for 30 minutes, 1.5 for 90 minutes)
- Time tracking resets when re-enabling watch

#### Combined Limits
- When both `max_turns` and `max_hours` are set, watch stops when either limit is reached first
- Both limits are tracked in the database and `.pylon_watch` file
- The hook logs which limit was reached when stopping

### Debugging

If the watch feature isn't working:

1. Check that `.claude/settings.local.json` exists in your project directory
2. Verify `.pylon_watch` file exists and has `"enabled": true`
3. Look for debug logs at `~/.pylon/hook_debug.log`
4. Test the hook manually: `echo '{"hook_event_name": "Stop", "cwd": ".", "stop_hook_active": false}' | pylon hook claude-stop`
5. Make sure `pylon` is in your PATH when Claude Code runs