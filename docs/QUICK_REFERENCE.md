# Pylon Quick Reference Guide

## For Orchestrators

### Essential Memory Commands
```bash
# WHO is on my team?
cat .pylon/TEAM_ROSTER.md

# WHAT are they working on?
cat .pylon/tasks/TASK_BOARD.md

# WHAT's the current requirement?
cat .pylon/SPECIFICATION.md | head -20

# WHO is actually active right now?
pylon list

# WHAT have we decided as a team?
cat CLAUDE.md
```

### Creating Your Team
```bash
# Initial team creation with orchestrator + 2 specialists
pylon create my_project --claude-code --panes 3

# Add specialist for specific task
pylon add my_project --claude-code --prompt "Backend developer: Build user authentication API with JWT"

# Add specialist with dependency awareness
pylon add my_project --claude-code --prompt "Frontend developer: Build login UI using API from my_project_1"
```

### Task Management (Python)
```python
from pylon.utils.task_board import TaskBoard
board = TaskBoard()

# Create high-priority task
task_id = board.create_task(
    title="Fix authentication bug",
    assignee="my_project_1",
    priority="HIGH"
)

# Update when complete
board.update_task_status(task_id, "DONE")
```

### Team Announcements
```bash
# Write to CLAUDE.md for ALL agents to see
cat >> CLAUDE.md << 'EOF'

## 📢 ANNOUNCEMENT - $(date)
### API Breaking Change
All endpoints now require /api/v2/ prefix
EOF
```

### Memory Loss Recovery
```bash
# If you forget everything, run these in order:
cat .pylon/TEAM_ROSTER.md        # See your team
cat .pylon/tasks/TASK_BOARD.md   # See current tasks
cat .pylon/SPECIFICATION.md      # See requirements
cat CLAUDE.md | tail -50          # See recent decisions
pylon list                        # See who's active
```

## For Specialists

### Startup Checklist
```bash
# 1. Check shared memory for announcements
cat CLAUDE.md | tail -30

# 2. Check your assigned tasks
ls .pylon/tasks/ | grep $(whoami)
cat .pylon/tasks/TASK-*.md  # Read your task details

# 3. Report to orchestrator
pylon send-prompt my_project_0 "Starting work on [task description]"
```

### Communication Protocol
```bash
# Report progress
pylon send-prompt my_project_0 "Progress: Completed database schema, starting API"

# Notify dependent agents
pylon send-prompt my_project_2 "DEPENDENCY_READY: User API ready at /api/users"

# Ask for help
pylon send-prompt my_project_0 "BLOCKED: Need database credentials"

# MANDATORY: Report completion
pylon send-prompt my_project_0 "TASK_COMPLETE: User authentication API complete with tests"
```

### Sharing Discoveries
```bash
# Team-wide important discovery
cat >> CLAUDE.md << 'EOF'

## 📝 NOTE from my_project_1 - $(date)
### Performance Issue Found
The database queries need indexing on user_id and email fields
EOF
```

## File Structure Overview

```
your_project/
│
├── CLAUDE.md                    # 🧠 Shared long-term memory
│   └── Team decisions, API contracts, conventions
│
├── .pylon/
│   ├── TEAM_ROSTER.md          # 👥 Current team members
│   ├── TEAM_ROSTER.json        # Team data (auto-generated)
│   │
│   ├── SPECIFICATION.md        # 📋 Requirements and plans
│   ├── PYLON.md               # 📊 Progress tracking
│   │
│   ├── tasks/
│   │   ├── TASK_BOARD.md     # 📌 All tasks overview
│   │   ├── board.json        # Task data (auto-generated)
│   │   ├── TASK-ABC123.md    # Individual task details
│   │   └── agent_TASK-*.md   # Agent-specific task views
│   │
│   ├── prompts/               # System prompts for agents
│   └── communication_history.jsonl  # Message log
│
└── your_code_files/
```

## Task States

| Icon | State | Meaning | Action Required |
|------|-------|---------|-----------------|
| 📝 | TODO | Not started | Assign and begin |
| 🚀 | IN_PROGRESS | Being worked on | Monitor/Report progress |
| 👀 | REVIEW | Needs review | Review and approve |
| 🚫 | BLOCKED | Can't proceed | Resolve blocker |
| ✅ | DONE | Completed | Archive/Close |

## Common Workflows

### Orchestrator: New Feature
```bash
# 1. Assess requirement
cat >> .pylon/SPECIFICATION.md << 'EOF'
## New Feature: User Profiles
- Complexity: MAJOR
- Agents needed: 3
EOF

# 2. Create tasks (Python)
python3 << 'EOF'
from pylon.utils.task_board import TaskBoard
board = TaskBoard()
board.set_current_sprint("User Profiles Feature")
db_task = board.create_task("Design profile schema", assignee="my_project_1")
api_task = board.create_task("Profile CRUD API", assignee="my_project_2", dependencies=[db_task])
EOF

# 3. Spawn team (based on dependencies)
pylon add my_project --claude-code --prompt "Database expert: Design user profile schema"
# Wait for TASK_COMPLETE
pylon add my_project --claude-code --prompt "API developer: Build profile CRUD using schema from my_project_1"

# 4. Monitor
watch -n 5 'cat .pylon/tasks/TASK_BOARD.md | head -30'
```

### Specialist: Complete Task
```bash
# 1. Check assignment
cat .pylon/tasks/TASK_BOARD.md | grep $(whoami)

# 2. Start work
pylon send-prompt my_project_0 "Starting: User profile API"

# 3. Implement (your actual work here)
# ... write code, test, etc ...

# 4. Share if needed
cat >> CLAUDE.md << 'EOF'
## 📝 API Specification - $(date)
### User Profile Endpoints
- GET /api/v2/profiles/:id
- PUT /api/v2/profiles/:id
- DELETE /api/v2/profiles/:id
EOF

# 5. Complete
pylon send-prompt my_project_0 "TASK_COMPLETE: Profile API with full CRUD, tests passing"
```

## Emergency Commands

```bash
# Lost track of everything?
find .pylon -name "*.md" -exec basename {} \; | sort

# See all communication
cat .pylon/communication_history.jsonl | tail -20

# Check if agents are responding
pylon send-prompt my_project_1 "STATUS_CHECK: Are you working?"

# Force refresh roster (Python)
python3 -c "from pylon.utils.team_roster import TeamRoster; r = TeamRoster(); print(r.get_active_agents())"
```

## Tips

### For Orchestrators
- ✅ Check TEAM_ROSTER.md every few messages
- ✅ Update TASK_BOARD.md when receiving TASK_COMPLETE
- ✅ Write major decisions to CLAUDE.md
- ❌ Don't guess who's on your team - always check
- ❌ Don't spawn all agents at once - consider dependencies

### For Specialists  
- ✅ Read CLAUDE.md first for team knowledge
- ✅ Report TASK_COMPLETE immediately when done
- ✅ Share discoveries that affect others
- ❌ Don't create mock implementations
- ❌ Don't skip progress reports

## Remember

1. **Pylon Files** = Current work (who, what, when)
2. **CLAUDE.md** = Permanent knowledge (why, how)
3. **Check frequently** = Memory is ephemeral
4. **Update immediately** = Keep tracking current
5. **Communicate always** = Team coordination is key