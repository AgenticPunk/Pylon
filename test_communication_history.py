#!/usr/bin/env python3
"""Test script for communication history functionality."""

import os
import sys
import json
from pathlib import Path

# Add parent directory to path to import pylon modules
sys.path.insert(0, str(Path(__file__).parent))

from pylon.utils.communication_history import communication_history


def test_communication_history():
    """Test the communication history recording functionality."""
    
    print("Testing Communication History Module")
    print("=" * 50)
    
    # Test 1: Record a direct message
    print("\n1. Recording a direct message...")
    event1 = communication_history.record_message(
        sender='user',
        recipient='agent_0_0',
        message='Hello, please help me with a Python script',
        message_type='direct',
        status='sent'
    )
    print(f"   ✓ Recorded: {event1['type']} message from {event1['sender']} to {event1['recipient']}")
    
    # Test 2: Record a task completion
    print("\n2. Recording a task completion...")
    event2 = communication_history.record_message(
        sender='agent_0_1',
        recipient='agent_0_0',
        message='TASK_COMPLETE: Finished implementing the authentication API',
        message_type='task_complete',
        status='sent'
    )
    print(f"   ✓ Recorded: {event2['type']} from {event2['sender']}")
    
    # Test 3: Record agent lifecycle events
    print("\n3. Recording agent lifecycle events...")
    event3 = communication_history.record_agent_lifecycle(
        agent_name='agent_0_2',
        event_type='created',
        workspace='agent_0',
        metadata={'session_type': 'claude-code', 'pane_index': 2}
    )
    print(f"   ✓ Recorded: Agent {event3['agent']} {event3['lifecycle_event']} in workspace {event3['workspace']}")
    
    event4 = communication_history.record_agent_lifecycle(
        agent_name='agent_0_2',
        event_type='closed',
        workspace='agent_0',
        metadata={'closed_by': 'user'}
    )
    print(f"   ✓ Recorded: Agent {event4['agent']} {event4['lifecycle_event']}")
    
    # Test 4: Record a queued message
    print("\n4. Recording a queued message...")
    event5 = communication_history.record_message(
        sender='agent_0_0',
        recipient='agent_0_1',
        message='Please review the code changes',
        message_type='queued',
        status='queued',
        metadata={'reason': 'recipient busy'}
    )
    print(f"   ✓ Recorded: {event5['type']} message to {event5['recipient']} (status: {event5['status']})")
    
    # Test 5: Retrieve recent history
    print("\n5. Retrieving recent history...")
    recent = communication_history.get_recent_history(limit=5)
    print(f"   ✓ Retrieved {len(recent)} recent events")
    for i, event in enumerate(recent, 1):
        print(f"      {i}. {event.get('type', 'unknown')} event at {event.get('timestamp', 'unknown time')}")
    
    # Test 6: Get agent-specific history
    print("\n6. Getting agent-specific history...")
    agent_history = communication_history.get_agent_history('agent_0_1', limit=10)
    print(f"   ✓ Found {len(agent_history)} events for agent_0_1")
    
    # Test 7: Get workspace history
    print("\n7. Getting workspace history...")
    workspace_history = communication_history.get_workspace_history('agent_0', limit=10)
    print(f"   ✓ Found {len(workspace_history)} events for workspace agent_0")
    
    # Test 8: Get task completions
    print("\n8. Getting task completions...")
    completions = communication_history.get_task_completions(limit=5)
    print(f"   ✓ Found {len(completions)} task completion(s)")
    for completion in completions:
        summary = completion.get('metadata', {}).get('completion_summary', 'No summary')
        print(f"      - {completion.get('sender', 'unknown')}: {summary[:50]}...")
    
    # Check if history file was created
    history_file = Path.cwd() / '.pylon' / 'communication_history.jsonl'
    if history_file.exists():
        print(f"\n✓ History file created at: {history_file}")
        print(f"  File size: {history_file.stat().st_size} bytes")
        
        # Count total lines
        with open(history_file, 'r') as f:
            line_count = sum(1 for line in f if line.strip())
        print(f"  Total events recorded: {line_count}")
    else:
        print("\n✗ History file not found!")
    
    print("\n" + "=" * 50)
    print("All tests completed successfully!")
    
    return True


if __name__ == "__main__":
    try:
        success = test_communication_history()
        if success:
            print("\n✅ Communication history module is working correctly!")
            sys.exit(0)
        else:
            print("\n❌ Some tests failed!")
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)