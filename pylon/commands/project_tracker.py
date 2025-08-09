"""Project tracking commands for PYLON.md management."""

import click
import json
import sys
from pathlib import Path
from datetime import datetime


@click.group()
def project_tracker():
    """Manage project tracking with PYLON.md."""
    pass


@project_tracker.command(name='init')
@click.option('--project-name', prompt='Project name', help='Name of the project')
@click.option('--goal', prompt='Initial goal', help='Initial project goal')
def init(project_name, goal):
    """Initialize PYLON.md for project tracking."""
    # Create .pylon directory
    pylon_dir = Path.cwd() / '.pylon'
    pylon_dir.mkdir(exist_ok=True)
    
    # Create initial PYLON.md
    pylon_md = pylon_dir / 'PYLON.md'
    
    initial_content = f"""# Project: {project_name}

## Status
- **Started**: {datetime.now().isoformat()}
- **Phase**: Initial Development
- **Completeness**: 0%

## Current Goal
{goal}

## Progress
- [ ] Initial planning
- [ ] Create specialist agents
- [ ] Implementation
- [ ] Testing
- [ ] Review

## Active Agents
*No agents created yet*

## Completed Work
*No work completed yet*

## Next Steps
1. Analyze requirements
2. Plan architecture
3. Create specialist agents
4. Begin implementation

## Notes
- Project initialized by orchestrator
- Awaiting requirement analysis

## Review History
*No reviews yet*

---
*Last updated: {datetime.now().isoformat()}*
"""
    
    with open(pylon_md, 'w') as f:
        f.write(initial_content)
    
    print(json.dumps({
        'status': 'success',
        'message': f'Initialized PYLON.md for project: {project_name}',
        'file': str(pylon_md)
    }))


@project_tracker.command(name='update')
@click.option('--section', type=click.Choice(['goal', 'progress', 'agents', 'completed', 'next', 'notes', 'review']),
              help='Section to update')
@click.option('--content', help='Content to add/update')
@click.option('--append', is_flag=True, help='Append to section instead of replacing')
def update(section, content, append):
    """Update a section in PYLON.md."""
    pylon_md = Path.cwd() / '.pylon' / 'PYLON.md'
    
    if not pylon_md.exists():
        print(json.dumps({
            'status': 'error',
            'message': 'PYLON.md not found. Run "pylon project-tracker init" first.'
        }))
        sys.exit(1)
    
    # Read current content
    with open(pylon_md, 'r') as f:
        lines = f.readlines()
    
    # Map sections to their headers
    section_headers = {
        'goal': '## Current Goal',
        'progress': '## Progress',
        'agents': '## Active Agents',
        'completed': '## Completed Work',
        'next': '## Next Steps',
        'notes': '## Notes',
        'review': '## Review History'
    }
    
    header = section_headers.get(section)
    if not header:
        print(json.dumps({
            'status': 'error',
            'message': f'Unknown section: {section}'
        }))
        sys.exit(1)
    
    # Find section and update
    updated = False
    for i, line in enumerate(lines):
        if line.strip() == header:
            # Find the end of this section (next header or end of file)
            end_idx = len(lines)
            for j in range(i + 1, len(lines)):
                if lines[j].startswith('##'):
                    end_idx = j
                    break
            
            # Update content
            if append:
                # Append to existing content
                new_content = lines[i+1:end_idx]
                if content:
                    new_content.append(f"{content}\n")
            else:
                # Replace content
                new_content = [f"{content}\n\n"] if content else ["\n"]
            
            # Reconstruct file
            lines = lines[:i+1] + new_content + lines[end_idx:]
            updated = True
            break
    
    if updated:
        # Update timestamp
        for i, line in enumerate(lines):
            if line.startswith('*Last updated:'):
                lines[i] = f'*Last updated: {datetime.now().isoformat()}*\n'
                break
        
        # Write updated content
        with open(pylon_md, 'w') as f:
            f.writelines(lines)
        
        print(json.dumps({
            'status': 'success',
            'message': f'Updated {section} section in PYLON.md'
        }))
    else:
        print(json.dumps({
            'status': 'error',
            'message': f'Could not find section: {header}'
        }))
        sys.exit(1)


@project_tracker.command(name='add-agent')
@click.argument('agent_name')
@click.argument('task')
def add_agent(agent_name, task):
    """Add an agent to the Active Agents section."""
    pylon_md = Path.cwd() / '.pylon' / 'PYLON.md'
    
    if not pylon_md.exists():
        print(json.dumps({
            'status': 'error',
            'message': 'PYLON.md not found. Run "pylon project-tracker init" first.'
        }))
        sys.exit(1)
    
    # Read and update
    with open(pylon_md, 'r') as f:
        content = f.read()
    
    # Add agent to active agents section
    agent_line = f"- {agent_name}: {task}"
    
    # Find Active Agents section and add
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line == '## Active Agents':
            # Remove "No agents created yet" if present
            if i+1 < len(lines) and 'No agents created yet' in lines[i+1]:
                lines[i+1] = agent_line
            else:
                # Add to existing list
                j = i + 1
                while j < len(lines) and not lines[j].startswith('##'):
                    if lines[j].strip() == '':
                        lines.insert(j, agent_line)
                        break
                    j += 1
            break
    
    # Write back
    with open(pylon_md, 'w') as f:
        f.write('\n'.join(lines))
    
    print(json.dumps({
        'status': 'success',
        'message': f'Added agent {agent_name} to PYLON.md'
    }))


@project_tracker.command(name='complete-task')
@click.argument('task_description')
@click.option('--agent', help='Agent who completed the task')
def complete_task(task_description, agent):
    """Mark a task as complete in PYLON.md."""
    pylon_md = Path.cwd() / '.pylon' / 'PYLON.md'
    
    if not pylon_md.exists():
        print(json.dumps({
            'status': 'error',
            'message': 'PYLON.md not found.'
        }))
        sys.exit(1)
    
    with open(pylon_md, 'r') as f:
        lines = f.readlines()
    
    # Update progress section (mark task as complete)
    updated = False
    for i, line in enumerate(lines):
        if '- [ ]' in line and task_description.lower() in line.lower():
            agent_info = f" (completed by {agent})" if agent else ""
            lines[i] = line.replace('- [ ]', '- [x]').rstrip() + agent_info + '\n'
            updated = True
            break
    
    # Add to completed work section
    for i, line in enumerate(lines):
        if line.strip() == '## Completed Work':
            # Find insertion point
            j = i + 1
            while j < len(lines) and not lines[j].startswith('##'):
                if lines[j].strip() == '' or '*No work completed yet*' in lines[j]:
                    completed_line = f"- {task_description}"
                    if agent:
                        completed_line += f" (by {agent})"
                    completed_line += f" - {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
                    
                    if '*No work completed yet*' in lines[j]:
                        lines[j] = completed_line
                    else:
                        lines.insert(j, completed_line)
                    break
                j += 1
            break
    
    if updated:
        with open(pylon_md, 'w') as f:
            f.writelines(lines)
        
        print(json.dumps({
            'status': 'success',
            'message': f'Marked task as complete: {task_description}'
        }))
    else:
        print(json.dumps({
            'status': 'warning',
            'message': f'Task not found in progress section: {task_description}'
        }))


@project_tracker.command(name='set-completeness')
@click.argument('percentage', type=int)
def set_completeness(percentage):
    """Set project completeness percentage."""
    pylon_md = Path.cwd() / '.pylon' / 'PYLON.md'
    
    if not pylon_md.exists():
        print(json.dumps({
            'status': 'error',
            'message': 'PYLON.md not found.'
        }))
        sys.exit(1)
    
    with open(pylon_md, 'r') as f:
        lines = f.readlines()
    
    # Update completeness
    updated = False
    for i, line in enumerate(lines):
        if '**Completeness**:' in line:
            lines[i] = f"- **Completeness**: {percentage}%\n"
            updated = True
            break
    
    if updated:
        with open(pylon_md, 'w') as f:
            f.writelines(lines)
        
        print(json.dumps({
            'status': 'success',
            'message': f'Set completeness to {percentage}%'
        }))
    else:
        print(json.dumps({
            'status': 'error',
            'message': 'Could not find completeness field'
        }))


@project_tracker.command(name='add-review')
@click.argument('reviewer')
@click.argument('completeness', type=int)
@click.option('--summary', help='Review summary')
def add_review(reviewer, completeness, summary):
    """Add a review entry to PYLON.md."""
    pylon_md = Path.cwd() / '.pylon' / 'PYLON.md'
    
    if not pylon_md.exists():
        print(json.dumps({
            'status': 'error',
            'message': 'PYLON.md not found.'
        }))
        sys.exit(1)
    
    with open(pylon_md, 'r') as f:
        lines = f.readlines()
    
    # Add review to history
    review_entry = f"""
### Review {datetime.now().strftime('%Y-%m-%d %H:%M')}
- **Reviewer**: {reviewer}
- **Completeness**: {completeness}%
- **Summary**: {summary or 'No summary provided'}

"""
    
    # Find review history section
    for i, line in enumerate(lines):
        if line.strip() == '## Review History':
            # Insert after header
            j = i + 1
            if j < len(lines) and '*No reviews yet*' in lines[j]:
                lines[j] = review_entry
            else:
                lines.insert(j, review_entry)
            break
    
    # Update overall completeness
    for i, line in enumerate(lines):
        if '**Completeness**:' in line:
            lines[i] = f"- **Completeness**: {completeness}%\n"
            break
    
    with open(pylon_md, 'w') as f:
        f.writelines(lines)
    
    print(json.dumps({
        'status': 'success',
        'message': f'Added review from {reviewer}'
    }))