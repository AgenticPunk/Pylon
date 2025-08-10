# Pylon Memory and Project Management System

## Overview

Pylon implements a sophisticated two-layer memory system to help orchestrators manage teams effectively while preserving Claude Code's built-in CLAUDE.md for shared long-term memory.

## Table of Contents
1. [Architecture](#architecture)
2. [Team Roster System](#team-roster-system)
3. [Task Board System](#task-board-system)
4. [Memory Layers](#memory-layers)
5. [Integration with Commands](#integration-with-commands)
6. [Developer Guide](#developer-guide)
7. [Best Practices](#best-practices)

## Architecture

```
┌─────────────────────────────────────────┐
│         Orchestrator (workspace_0)       │
│  - Checks TEAM_ROSTER.md for team info  │
│  - Manages TASK_BOARD.md for assignments│
│  - Writes to CLAUDE.md for announcements│
└─────────────┬───────────────────────────┘
              │
    ┌─────────┴─────────┬─────────────┐
    ▼                   ▼             ▼
┌─────────┐      ┌─────────┐    ┌─────────┐
│Agent_1  │      │Agent_2  │    │Agent_3  │
│-Backend │      │-Frontend│    │-Testing │
└─────────┘      └─────────┘    └─────────┘
     │                │              │
     └────────────────┴──────────────┘
                      │
              ▼───────────────▼
         CLAUDE.md      .pylon/
         (Shared)       (Tracking)
```

## Team Roster System

### Purpose
The Team Roster (`pylon/utils/team_roster.py`) provides persistent memory of team composition, preventing orchestrators from forgetting who's on their team.

### Core Features

#### 1. Automatic Tracking
```python
from pylon.utils.team_roster import TeamRoster

roster = TeamRoster(working_dir=Path.cwd())
roster.set_workspace("project_x")
roster.add_orchestrator("project_x_0", "Team Leader")
roster.add_agent(
    name="project_x_1",
    role="Backend Developer",
    responsibilities=["API Development", "Database Design"],
    dependencies=["project_x_2"],
    team="Backend Team"
)
```

#### 2. Generated Files
- **`.pylon/TEAM_ROSTER.json`** - Machine-readable data
- **`.pylon/TEAM_ROSTER.md`** - Human-readable markdown

#### 3. File Structure
```markdown
# 📋 TEAM ROSTER
*Last Updated: 2024-01-10T10:30:00*

## Workspace: project_x

## 🎯 Current Major Requirement
**Title**: User Authentication System
**Status**: IN_PROGRESS
**Started**: 2024-01-10T09:00:00

## 👑 Orchestrator
- **Name**: project_x_0
- **Role**: Team Leader & Manager

## 👥 Active Team Members

### project_x_1
- **Status**: ACTIVE
- **Role**: Backend Developer
- **Responsibilities**:
  - API Development
  - Database Design
- **Current Task**: Building user authentication API
- **Dependencies**: project_x_2

## 🗄️ Previously Closed Agents
- project_x_3: Frontend Developer (closed: 2024-01-09)
```

### Key Methods

| Method | Description | Usage |
|--------|-------------|-------|
| `add_agent()` | Add new team member | Called by `pylon add` |
| `update_agent_status()` | Update agent's work status | ACTIVE, WORKING, WAITING |
| `complete_agent_task()` | Mark task as done | Moves to completed list |
| `close_agent()` | Move to history | Called by `pylon close` |
| `set_current_requirement()` | Track current sprint | Major requirement tracking |

## Task Board System

### Purpose
The Task Board (`pylon/utils/task_board.py`) provides dynamic task management similar to TAPD or Linear, tracking assignments and progress.

### Core Features

#### 1. Task Management
```python
from pylon.utils.task_board import TaskBoard

board = TaskBoard()
task_id = board.create_task(
    title="Implement login endpoint",
    description="POST /api/login with JWT",
    assignee="project_x_1",
    priority="HIGH",
    requirements=["JWT library", "bcrypt"],
    dependencies=["TASK-001"]
)

board.update_task_status(task_id, "IN_PROGRESS")
board.add_comment(task_id, "project_x_0", "Use refresh tokens")
```

#### 2. Generated Files
- **`.pylon/tasks/TASK_BOARD.md`** - Main board view
- **`.pylon/tasks/TASK-XXXXX.md`** - Individual task files
- **`.pylon/tasks/agent_name_TASK-XXXXX.md`** - Agent-specific views

#### 3. Task Board Structure
```markdown
# 📋 TASK BOARD
*Last Updated: 2024-01-10T10:30:00*

## 🎯 Current Sprint: Authentication System

## 📝 TODO
- **[TASK-A1B2C3D4]** Create user model → *project_x_1*
  🔴 HIGH PRIORITY

## 🚀 IN PROGRESS
- **[TASK-E5F6G7H8]** Build login API → *project_x_1*
  Started: 2024-01-10

## 👀 IN REVIEW
- **[TASK-I9J0K1L2]** Setup database → *project_x_2*
  Reviewer: project_x_0

## 🚫 BLOCKED
- **[TASK-M3N4O5P6]** Frontend login form → *project_x_3*
  Reason: Waiting for API completion

## ✅ RECENTLY COMPLETED
- ~~[TASK-Q7R8S9T0] Initialize project~~ (2024-01-09)
```

### Task States

| State | Description | Next Actions |
|-------|-------------|--------------|
| TODO | Not started | Assign and start |
| IN_PROGRESS | Being worked on | Monitor progress |
| REVIEW | Needs review | Review and approve |
| BLOCKED | Can't proceed | Resolve blocker |
| DONE | Completed | Archive |

## Memory Layers

### Layer 1: Pylon Project Management
**Purpose**: Operational tracking and team coordination

| File | Purpose | Updated By |
|------|---------|------------|
| `.pylon/TEAM_ROSTER.md` | Current team members | `pylon create/add/close` |
| `.pylon/tasks/TASK_BOARD.md` | Task assignments | Task board API |
| `.pylon/SPECIFICATION.md` | Requirements | Orchestrator |
| `.pylon/communication_history.jsonl` | Message log | `pylon send-prompt` |

### Layer 2: CLAUDE.md (Shared Memory)
**Purpose**: Long-term knowledge and team-wide announcements

```markdown
# CLAUDE.md Example

## 📢 ANNOUNCEMENT - 2024-01-10
### API Contract Finalized
All agents: Use /api/v2/ prefix for new endpoints

## 📝 NOTE from project_x_1 - 2024-01-09
### Database Schema Decision
Using PostgreSQL with UUID primary keys

## 🔧 CONVENTION - 2024-01-08
### Error Handling Standard
All APIs return { success: boolean, data?: any, error?: string }
```

### When to Use Each Layer

| Information Type | Use Pylon Files | Use CLAUDE.md |
|-----------------|-----------------|---------------|
| Current team roster | ✅ | ❌ |
| Task assignments | ✅ | ❌ |
| Sprint tracking | ✅ | ❌ |
| Agent status | ✅ | ❌ |
| Architecture decisions | ❌ | ✅ |
| API contracts | ❌ | ✅ |
| Shared conventions | ❌ | ✅ |
| Critical discoveries | ❌ | ✅ |

## Integration with Commands

### pylon create
```python
# In pylon/commands/create.py
roster = TeamRoster(working_dir=Path(working_dir))
roster.set_workspace(window_alias)

if i == 0:  # First pane is orchestrator
    roster.add_orchestrator(pane_alias, f"Orchestrator - {window_alias}")
else:  # Other panes are specialists
    roster.add_agent(
        name=pane_alias,
        role=f"Specialist {i}",
        responsibilities=["Assigned tasks"],
        team="Initial Team"
    )
```

### pylon add
```python
# In pylon/commands/add.py
roster = TeamRoster(working_dir=Path(pane_info['pwd']))

# Extract role from prompt
role = detect_role_from_prompt(initial_prompt)
roster.add_agent(
    name=pane_alias,
    role=role,
    responsibilities=[extract_first_sentence(initial_prompt)],
    team=window_alias
)
```

### pylon close
```python
# In pylon/commands/close.py
roster = TeamRoster()
roster.close_agent(pane['alias'], reason="Window closed by user")
```

## Developer Guide

### Creating a Custom Task
```python
from pylon.utils.task_board import TaskBoard

def create_feature_tasks(feature_name):
    board = TaskBoard()
    
    # Create parent task
    parent_id = board.create_task(
        title=f"Implement {feature_name}",
        priority="HIGH"
    )
    
    # Create subtasks
    db_task = board.create_task(
        title=f"Database schema for {feature_name}",
        assignee="project_x_1",
        dependencies=[]
    )
    
    api_task = board.create_task(
        title=f"API endpoints for {feature_name}",
        assignee="project_x_2",
        dependencies=[db_task]
    )
    
    ui_task = board.create_task(
        title=f"UI for {feature_name}",
        assignee="project_x_3",
        dependencies=[api_task]
    )
    
    return [db_task, api_task, ui_task]
```

### Updating Agent Status
```python
from pylon.utils.team_roster import TeamRoster

def handle_task_complete(agent_name, task_description):
    roster = TeamRoster()
    
    # Update agent's completed tasks
    roster.complete_agent_task(agent_name, task_description)
    
    # Update agent status
    roster.update_agent_status(agent_name, "ACTIVE")
    
    # Check if requirement is complete
    if all_tasks_complete():
        roster.complete_current_requirement()
```

### Writing to CLAUDE.md
```python
def announce_to_team(title, message):
    """Write important announcement to CLAUDE.md"""
    from datetime import datetime
    
    with open("CLAUDE.md", "a") as f:
        f.write(f"\n## 📢 ANNOUNCEMENT - {datetime.now().isoformat()}\n")
        f.write(f"### {title}\n")
        f.write(f"{message}\n\n")
```

## Best Practices

### For Orchestrators

1. **Memory Check Routine**
   ```bash
   # Start of session
   cat .pylon/TEAM_ROSTER.md
   cat .pylon/tasks/TASK_BOARD.md
   cat CLAUDE.md | tail -20
   ```

2. **Task Creation Pattern**
   - Always assign to specific agent
   - Set clear dependencies
   - Use priority levels (HIGH, NORMAL, LOW)
   - Add requirements and success criteria

3. **Team Announcements**
   ```bash
   # Important decisions go to CLAUDE.md
   cat >> CLAUDE.md << 'EOF'
   
   ## 📢 ANNOUNCEMENT - $(date)
   ### Database Migration Required
   All agents: We're moving from SQLite to PostgreSQL
   EOF
   ```

### For Specialists

1. **Startup Routine**
   ```bash
   # First: Check shared memory
   cat CLAUDE.md | tail -30
   
   # Second: Check your tasks
   ls .pylon/tasks/ | grep $(whoami)
   
   # Third: Report to orchestrator
   pylon send-prompt workspace_0 "Starting work on assigned tasks"
   ```

2. **Discovery Sharing**
   - Local findings → Report to orchestrator
   - Team-wide impact → Write to CLAUDE.md
   - Task updates → Update task board

### For Developers

1. **File Organization**
   ```
   project/
   ├── CLAUDE.md                 # Shared long-term memory
   ├── .pylon/
   │   ├── TEAM_ROSTER.md       # Current team
   │   ├── TEAM_ROSTER.json     # Team data
   │   ├── SPECIFICATION.md     # Requirements
   │   ├── PYLON.md            # Progress tracking
   │   ├── communication_history.jsonl
   │   ├── prompts/            # Agent prompts
   │   └── tasks/
   │       ├── TASK_BOARD.md   # Task overview
   │       ├── board.json      # Task data
   │       └── TASK-*.md       # Individual tasks
   ```

2. **Error Handling**
   ```python
   try:
       roster = TeamRoster()
       roster.add_agent(name, role)
   except FileNotFoundError:
       # Roster doesn't exist, initialize
       roster = TeamRoster()
       roster.set_workspace(workspace)
   ```

3. **Testing**
   ```python
   # See tests/test_team_tracking.py
   def test_integration():
       roster = TeamRoster(working_dir=test_dir)
       board = TaskBoard(working_dir=test_dir)
       
       # Create workspace and team
       roster.set_workspace("test")
       roster.add_orchestrator("test_0")
       
       # Create and assign task
       task_id = board.create_task("Test task", assignee="test_1")
       roster.update_agent_task("test_1", f"Working on {task_id}")
       
       # Verify synchronization
       assert roster.get_agent_info("test_1")['current_task'] == f"Working on {task_id}"
   ```

## Troubleshooting

### Common Issues

1. **"Can't remember my team"**
   - Solution: Check `.pylon/TEAM_ROSTER.md`
   - Verify: `pylon list` shows active agents

2. **"Lost track of tasks"**
   - Solution: Check `.pylon/tasks/TASK_BOARD.md`
   - Verify: Task files exist in `.pylon/tasks/`

3. **"CLAUDE.md vs Pylon files confusion"**
   - Pylon files = Current work tracking
   - CLAUDE.md = Permanent team knowledge

4. **"Roster not updating"**
   - Ensure `.pylon/` directory exists
   - Check file permissions
   - Verify commands include roster updates

## Summary

The Pylon memory and project management system provides:

1. **Persistent Team Awareness** - Never forget who's on your team
2. **Dynamic Task Tracking** - Always know who's doing what
3. **Two-Layer Memory** - Operational (Pylon) + Strategic (CLAUDE.md)
4. **Automatic Updates** - Commands update tracking automatically
5. **Human-Readable Output** - Markdown files for easy reading

This ensures orchestrators maintain full awareness of their team while preserving Claude Code's powerful CLAUDE.md for critical shared knowledge.