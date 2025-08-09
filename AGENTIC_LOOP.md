# Pylon Multi-Agent System: Agentic Loop Architecture

## Overview

The Pylon multi-agent system implements a sophisticated agentic loop that enables autonomous, parallel execution of complex tasks through orchestrated collaboration between multiple AI agents. This document describes the architecture, flow, and key components of this system.

## Core Concepts

### Agent Hierarchy

```mermaid
graph TD
    User[User] --> Orchestrator[Orchestrator Agent<br/>workspace_0]
    Orchestrator --> Agent1[Specialist Agent 1<br/>workspace_1]
    Orchestrator --> Agent2[Specialist Agent 2<br/>workspace_2]
    Orchestrator --> Agent3[Specialist Agent 3<br/>workspace_3]
    Orchestrator --> Reviewer[Reviewer Agent<br/>workspace_n]
    
    Agent1 -.->|TASK_COMPLETE| Orchestrator
    Agent2 -.->|TASK_COMPLETE| Orchestrator
    Agent3 -.->|TASK_COMPLETE| Orchestrator
    Reviewer -.->|NEXT_GOAL| Orchestrator
    
    style Orchestrator fill:#f9f,stroke:#333,stroke-width:4px
    style Reviewer fill:#9ff,stroke:#333,stroke-width:2px
```

### Agent Roles

1. **Orchestrator (workspace_0)**: The CEO/CTO of the project
   - Never writes code directly
   - Creates and manages specialist agents
   - Maintains project specification
   - Coordinates parallel execution
   - Makes strategic decisions

2. **Specialist Agents (workspace_1, workspace_2, etc.)**: The implementation team
   - Execute specific tasks independently
   - Write actual code and create deliverables
   - Report progress to orchestrator
   - Work in parallel with other specialists

3. **Reviewer Agent**: Quality assurance and goal generation
   - Analyzes completed work
   - Proposes improvements
   - Generates next goals (in infinite mode)
   - Provides quality metrics

## Standard Agentic Loop

```mermaid
flowchart TB
    Start([User Provides Requirements]) --> Spec[Orchestrator Writes Specification]
    Spec --> CreateAgents[Orchestrator Creates Specialist Agents]
    CreateAgents --> Parallel{Parallel Execution}
    
    Parallel --> Work1[Agent 1: Backend API]
    Parallel --> Work2[Agent 2: Frontend UI]
    Parallel --> Work3[Agent 3: Database Schema]
    
    Work1 --> Report1[Report: TASK_COMPLETE]
    Work2 --> Report2[Report: TASK_COMPLETE]
    Work3 --> Report3[Report: TASK_COMPLETE]
    
    Report1 --> Collect[Orchestrator Collects Reports]
    Report2 --> Collect
    Report3 --> Collect
    
    Collect --> Review[Spawn Reviewer Agent]
    Review --> Feedback[Reviewer Provides Feedback]
    Feedback --> Decision{Quality Check}
    
    Decision -->|Needs Improvement| CreateMore[Create More Agents]
    CreateMore --> Parallel
    
    Decision -->|Complete| End([Project Complete])
    
    style Start fill:#e1f5fe
    style End fill:#c8e6c9
    style Parallel fill:#fff9c4
```

## Infinite Improvement Loop

When created with the `--infinite` flag, the system enters a continuous improvement cycle:

```mermaid
flowchart LR
    subgraph Iteration1[Iteration 1]
        Req1[Initial Requirements] --> Work1[Build Core Features]
        Work1 --> Rev1[Review & Complete]
    end
    
    subgraph Iteration2[Iteration 2]
        Goal2[NEXT_GOAL: Add Auth] --> Work2[Implement Auth]
        Work2 --> Rev2[Review & Complete]
    end
    
    subgraph Iteration3[Iteration 3]
        Goal3[NEXT_GOAL: Add API] --> Work3[Build REST API]
        Work3 --> Rev3[Review & Complete]
    end
    
    Rev1 --> Goal2
    Rev2 --> Goal3
    Rev3 --> GoalN[NEXT_GOAL: ...]
    
    style Iteration1 fill:#e8f5e9
    style Iteration2 fill:#fff3e0
    style Iteration3 fill:#f3e5f5
```

## Communication Flow

### Message Types and Protocol

```mermaid
sequenceDiagram
    participant User
    participant Orchestrator
    participant Agent1
    participant Agent2
    participant Queue
    
    User->>Orchestrator: Initial Requirements
    Orchestrator->>Orchestrator: Write SPECIFICATION.md
    
    par Create Agents
        Orchestrator->>Agent1: pylon add (create)
        and
        Orchestrator->>Agent2: pylon add (create)
    end
    
    par Agent Work
        Agent1->>Agent1: Work on Task
        and
        Agent2->>Agent2: Work on Task
    end
    
    Agent1->>Orchestrator: TASK_COMPLETE: API done
    Agent2->>Queue: Message (if busy)
    Queue->>Orchestrator: Delivered when ready
    Agent2->>Orchestrator: TASK_COMPLETE: UI done
    
    Orchestrator->>Orchestrator: Update PYLON.md
    Orchestrator->>User: Project Status
```

### Message Queue System

Messages between agents are intelligently queued when recipients are busy:

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Busy: Receive Task
    Busy --> MessageQueued: New Message Arrives
    MessageQueued --> ProcessQueue: Task Complete
    ProcessQueue --> Busy: Process Queued Message
    Busy --> Idle: No More Tasks
    Idle --> [*]
```

## Key Components

### 1. Specification-Driven Development

```mermaid
graph TB
    Spec[".pylon/SPECIFICATION.md"] --> Req[Requirements]
    Spec --> Arch[Architecture]
    Spec --> WBS[Work Breakdown]
    Spec --> Success[Success Criteria]
    
    WBS --> Agent1[Agent 1 Tasks]
    WBS --> Agent2[Agent 2 Tasks]
    WBS --> Agent3[Agent 3 Tasks]
```

### 2. Progress Tracking

```mermaid
graph LR
    PYLON[".pylon/PYLON.md"] --> Goals[Current Goals]
    PYLON --> Progress[Progress Tracking]
    PYLON --> Active[Active Agents]
    PYLON --> Complete[Completed Work]
    PYLON --> Next[Next Steps]
```

### 3. Communication History

All agent interactions are recorded in `.pylon/communication_history.jsonl`:

```mermaid
graph TB
    Events[Communication Events] --> Direct[Direct Messages]
    Events --> Queued[Queued Messages]
    Events --> Complete[Task Completions]
    Events --> Lifecycle[Agent Lifecycle]
    
    Direct --> History[history.jsonl]
    Queued --> History
    Complete --> History
    Lifecycle --> History
```

## Pylon Commands in the Loop

### Agent Creation and Management

```mermaid
graph TB
    Create["pylon create workspace --claude-code"] --> Orchestrator
    Add["pylon add workspace --claude-code"] --> Specialist
    SendPrompt["pylon send-prompt agent_0_1 'message'"] --> Communication
    Close["pylon close agent_0_1"] --> Cleanup
    
    Orchestrator --> ManageTeam[Team Management]
    Specialist --> ExecuteTask[Task Execution]
    Communication --> Coordination[Agent Coordination]
    Cleanup --> ResourceMgmt[Resource Management]
```

## Automation Features

### Continue Control

```mermaid
stateDiagram-v2
    [*] --> Working: Agent Working
    Working --> Complete: TASK_COMPLETE
    Complete --> Check: Check Continue Strategy
    
    Check --> Continue: Strategy: on-work
    Check --> Stop: Strategy: manual
    Check --> Wait: Strategy: on-message
    
    Continue --> Working: New Task Available
    Wait --> Working: Message Received
    Stop --> [*]: Agent Stops
```

### Project Tracking

```mermaid
graph TB
    Init["pylon project-tracker init"] --> Track[Active Tracking]
    Track --> AddAgent["add-agent: Register Agent"]
    Track --> CompleteTask["complete-task: Mark Done"]
    Track --> SetComplete["set-completeness: Update %"]
    Track --> Review["add-review: Record Feedback"]
    
    Review --> Metrics[Project Metrics]
```

## Best Practices

### 1. Parallel Execution Pattern

```mermaid
graph TB
    Orchestrator[Orchestrator] --> CreateAll[Create All Agents At Once]
    CreateAll --> P1[Agent 1]
    CreateAll --> P2[Agent 2]
    CreateAll --> P3[Agent 3]
    CreateAll --> P4[Agent 4]
    
    P1 --> W1[Working...]
    P2 --> W2[Working...]
    P3 --> W3[Working...]
    P4 --> W4[Working...]
    
    W1 --> TC1[TASK_COMPLETE]
    W2 --> TC2[TASK_COMPLETE]
    W3 --> TC3[TASK_COMPLETE]
    W4 --> TC4[TASK_COMPLETE]
    
    style CreateAll fill:#ffeb3b
```

### 2. Review Cycle Pattern

```mermaid
graph TB
    Complete[All Tasks Complete] --> SpawnReviewer[Spawn Reviewer]
    SpawnReviewer --> Analyze[Analyze Project]
    Analyze --> Rate[Rate Completeness]
    
    Rate --> LowScore{Score < 90%?}
    LowScore -->|Yes| MoreWork[Create Agents for Gaps]
    LowScore -->|No| CheckImprovements{Improvements Suggested?}
    
    CheckImprovements -->|Yes| Enhancement[Consider Enhancements]
    CheckImprovements -->|No| Done[Mark Complete]
    
    MoreWork --> Complete
    Enhancement --> Complete
```

### 3. Infinite Loop Decision Tree

```mermaid
graph TD
    Check[Check .pylon/INFINITE_LOOP] --> Exists{File Exists?}
    Exists -->|Yes| InfiniteMode[Infinite Mode Active]
    Exists -->|No| StandardMode[Standard Mode]
    
    InfiniteMode --> CompleteGoal[Complete Current Goal]
    CompleteGoal --> AutoReviewer[Auto-Spawn Reviewer]
    AutoReviewer --> NextGoal[Generate NEXT_GOAL]
    NextGoal --> NewIteration[Start New Iteration]
    NewIteration --> CompleteGoal
    
    StandardMode --> CompleteProject[Complete Project]
    CompleteProject --> UserDecision[User Decides Next]
```

## Implementation Example

### Starting an Infinite Loop Project

```bash
# 1. Create workspace with infinite mode
pylon create my_app --claude-code --infinite --prompt "Build a task management system"

# 2. Orchestrator automatically:
#    - Writes specification
#    - Creates specialist agents
#    - Manages parallel execution
#    - Spawns reviewers
#    - Continues improving forever

# 3. Monitor progress
pylon list                    # See active agents
pylon history --workspace my_app  # View communications
cat .pylon/PYLON.md          # Check project status
```

### Communication Flow Example

```bash
# Orchestrator creates specialists
pylon add my_app --claude-code --prompt "You are a backend developer..."
pylon add my_app --claude-code --prompt "You are a frontend developer..."

# Specialists report back
pylon send-prompt my_app_0 "TASK_COMPLETE: REST API implemented"

# Orchestrator coordinates
pylon send-prompt my_app_1 "The API is ready at /api/v1"

# Spawn reviewer when complete
pylon add my_app --claude-code --prompt "You are a PROJECT REVIEWER..."
```

## Advantages of the Pylon Agentic Loop

1. **True Parallelism**: Multiple independent AI agents working simultaneously
2. **Autonomous Operation**: Self-organizing teams with minimal human intervention
3. **Continuous Improvement**: Infinite loop mode for endless enhancement
4. **Intelligent Coordination**: Message queuing and state management
5. **Full Visibility**: Communication history and progress tracking
6. **Scalable Architecture**: Add agents dynamically as needed
7. **Quality Assurance**: Built-in review cycles and quality gates

## Conclusion

The Pylon multi-agent system represents a sophisticated approach to autonomous software development, combining parallel execution, intelligent coordination, and continuous improvement into a powerful agentic loop that can tackle complex projects with minimal human oversight.

The system's strength lies in its ability to maintain multiple independent AI agents working in concert, each with its own context and specialization, orchestrated by a strategic leader that never loses sight of the bigger picture.