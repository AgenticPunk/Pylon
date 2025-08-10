#!/usr/bin/env python3
"""Test script for team tracking and task board functionality."""

import sys
import os
from pathlib import Path
import tempfile
import shutil
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pylon.utils.team_roster import TeamRoster
from pylon.utils.task_board import TaskBoard


def test_team_roster():
    """Test team roster functionality."""
    print("Testing Team Roster...")
    
    # Create temp directory
    test_dir = Path(tempfile.mkdtemp())
    
    try:
        # Initialize roster
        roster = TeamRoster(working_dir=test_dir)
        
        # Set workspace
        roster.set_workspace("test_workspace")
        print("  ✓ Workspace set")
        
        # Add orchestrator
        roster.add_orchestrator("test_workspace_0", "Team Leader")
        print("  ✓ Orchestrator added")
        
        # Add agents
        roster.add_agent(
            "test_workspace_1",
            role="Backend Developer",
            responsibilities=["Build API", "Database design"],
            team="Backend Team"
        )
        roster.add_agent(
            "test_workspace_2",
            role="Frontend Developer",
            responsibilities=["Build UI", "User experience"],
            dependencies=["test_workspace_1"],
            team="Frontend Team"
        )
        print("  ✓ Agents added")
        
        # Update agent status
        roster.update_agent_status("test_workspace_1", "IN_PROGRESS")
        roster.update_agent_task("test_workspace_1", "Building user authentication API")
        print("  ✓ Agent status updated")
        
        # Complete a task
        roster.complete_agent_task("test_workspace_1", "Setup database schema")
        print("  ✓ Task completed")
        
        # Set current requirement
        roster.set_current_requirement(
            "User Authentication System",
            "Build complete auth with login, logout, and JWT tokens"
        )
        print("  ✓ Current requirement set")
        
        # Close an agent
        roster.close_agent("test_workspace_2", "Frontend work postponed")
        print("  ✓ Agent closed")
        
        # Check files were created
        roster_md = test_dir / '.pylon' / 'TEAM_ROSTER.md'
        roster_json = test_dir / '.pylon' / 'TEAM_ROSTER.json'
        
        if roster_md.exists() and roster_json.exists():
            print("  ✓ Roster files created")
            
            # Read and verify markdown content
            with open(roster_md, 'r') as f:
                content = f.read()
                if "test_workspace_0" in content and "Backend Developer" in content:
                    print("  ✓ Roster content correct")
                else:
                    print("  ✗ Roster content incorrect")
                    return False
        else:
            print("  ✗ Roster files not created")
            return False
        
        # Test retrieval functions
        agent_info = roster.get_agent_info("test_workspace_1")
        if agent_info and agent_info['role'] == "Backend Developer":
            print("  ✓ Agent retrieval works")
        else:
            print("  ✗ Agent retrieval failed")
            return False
        
        return True
        
    finally:
        # Clean up
        shutil.rmtree(test_dir)


def test_task_board():
    """Test task board functionality."""
    print("\nTesting Task Board...")
    
    # Create temp directory
    test_dir = Path(tempfile.mkdtemp())
    
    try:
        # Initialize board
        board = TaskBoard(working_dir=test_dir)
        
        # Set sprint
        board.set_current_sprint("Sprint 1: Authentication")
        print("  ✓ Sprint set")
        
        # Create tasks
        task1 = board.create_task(
            title="Create login endpoint",
            description="POST /api/login with email/password",
            assignee="test_workspace_1",
            priority="HIGH",
            requirements=["JWT library", "Password hashing"]
        )
        print(f"  ✓ Task created: {task1}")
        
        task2 = board.create_task(
            title="Build login UI",
            description="Login form with validation",
            assignee="test_workspace_2",
            dependencies=[task1]
        )
        print(f"  ✓ Task created: {task2}")
        
        # Update task status
        board.update_task_status(task1, "IN_PROGRESS", "Started implementation")
        print("  ✓ Task status updated")
        
        # Add comment
        board.add_comment(task1, "test_workspace_0", "Please use bcrypt for hashing")
        print("  ✓ Comment added")
        
        # Block a task
        board.block_task(task2, "Waiting for API to be completed")
        print("  ✓ Task blocked")
        
        # Complete task
        board.update_task_status(task1, "DONE", "API endpoint completed and tested")
        print("  ✓ Task completed")
        
        # Check files
        board_md = test_dir / '.pylon' / 'tasks' / 'TASK_BOARD.md'
        board_json = test_dir / '.pylon' / 'tasks' / 'board.json'
        task1_file = test_dir / '.pylon' / 'tasks' / f'{task1}.md'
        
        if board_md.exists() and board_json.exists() and task1_file.exists():
            print("  ✓ Board files created")
            
            # Verify content
            with open(board_md, 'r') as f:
                content = f.read()
                if "Sprint 1: Authentication" in content and "Create login endpoint" in content:
                    print("  ✓ Board content correct")
                else:
                    print("  ✗ Board content incorrect")
                    return False
        else:
            print("  ✗ Board files not created")
            return False
        
        # Test retrieval
        agent_tasks = board.get_agent_tasks("test_workspace_1")
        if agent_tasks and len(agent_tasks) == 1:
            print("  ✓ Agent task retrieval works")
        else:
            print("  ✗ Agent task retrieval failed")
            return False
        
        return True
        
    finally:
        # Clean up
        shutil.rmtree(test_dir)


def test_integration():
    """Test roster and board working together."""
    print("\nTesting Integration...")
    
    # Create temp directory
    test_dir = Path(tempfile.mkdtemp())
    
    try:
        # Initialize both
        roster = TeamRoster(working_dir=test_dir)
        board = TaskBoard(working_dir=test_dir)
        
        # Setup workspace
        roster.set_workspace("project_x")
        roster.add_orchestrator("project_x_0")
        board.set_current_sprint("Feature: User Management")
        
        # Add agent and assign task
        roster.add_agent("project_x_1", "Full Stack Developer", ["Implement user CRUD"])
        task_id = board.create_task(
            "Implement user CRUD operations",
            assignee="project_x_1",
            priority="HIGH"
        )
        
        # Simulate work
        roster.update_agent_task("project_x_1", f"Working on {task_id}")
        board.update_task_status(task_id, "IN_PROGRESS")
        
        # Complete work
        board.update_task_status(task_id, "DONE")
        roster.complete_agent_task("project_x_1", "User CRUD implementation")
        
        print("  ✓ Integration workflow completed")
        
        # Verify both systems are in sync
        roster_md = test_dir / '.pylon' / 'TEAM_ROSTER.md'
        board_md = test_dir / '.pylon' / 'tasks' / 'TASK_BOARD.md'
        
        if roster_md.exists() and board_md.exists():
            with open(roster_md, 'r') as f:
                roster_content = f.read()
            with open(board_md, 'r') as f:
                board_content = f.read()
            
            if "project_x_1" in roster_content and "CRUD" in board_content:
                print("  ✓ Both systems synchronized")
                return True
            else:
                # Debug output
                print(f"  Debug: 'project_x_1' in roster: {'project_x_1' in roster_content}")
                print(f"  Debug: 'CRUD' in board: {'CRUD' in board_content}")
        
        print("  ✗ Systems not synchronized")
        return False
        
    finally:
        # Clean up
        shutil.rmtree(test_dir)


def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing Team Tracking System")
    print("=" * 60)
    
    tests = [
        test_team_roster,
        test_task_board,
        test_integration
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"  ✗ Test failed with error: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    print("\n" + "=" * 60)
    if all(results):
        print("✅ All team tracking tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())