#!/usr/bin/env python3
"""Test script for Codex CLI support in Pylon."""

import subprocess
import json
import time
import sys

def run_command(cmd):
    """Run a command and return its output."""
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None
    
    # Try to parse as JSON - pylon outputs multiple JSON lines
    lines = result.stdout.strip().split('\n')
    for line in reversed(lines):  # Start from the last line
        if line.strip():
            try:
                parsed = json.loads(line)
                if isinstance(parsed, dict) and 'status' in parsed:
                    return parsed
            except json.JSONDecodeError:
                continue
    
    # If no valid JSON found, return stdout
    return result.stdout

def test_codex_create():
    """Test creating a Codex session."""
    print("\n=== Testing Codex create ===")
    
    # Create a Codex session
    result = run_command("pylon create test_codex --codex")
    if result and isinstance(result, dict) and result.get('status') == 'success':
        print(f"✅ Created Codex session: {result.get('codename')}")
        return result.get('codename')
    else:
        print("❌ Failed to create Codex session")
        if isinstance(result, str):
            print(f"   Output: {result}")
        return None

def test_codex_add(window_alias):
    """Test adding a Codex pane to existing window."""
    print(f"\n=== Testing Codex add to {window_alias} ===")
    
    result = run_command(f"pylon add {window_alias} --codex")
    if result and isinstance(result, dict) and result.get('status') == 'success':
        print(f"✅ Added Codex pane to {window_alias}")
        return True
    else:
        print(f"❌ Failed to add Codex pane to {window_alias}")
        return False

def test_codex_with_prompt():
    """Test creating Codex session with initial prompt."""
    print("\n=== Testing Codex with prompt ===")
    
    result = run_command('pylon create test_codex_prompt --codex --prompt "You are a Python expert. Help me build a web scraper."')
    if result and isinstance(result, dict) and result.get('status') == 'success':
        print(f"✅ Created Codex session with prompt: {result.get('codename')}")
        return result.get('codename')
    else:
        print("❌ Failed to create Codex session with prompt")
        return None

def test_codex_multi_pane():
    """Test creating Codex session with multiple panes."""
    print("\n=== Testing Codex multi-pane ===")
    
    result = run_command("pylon create test_codex_multi --codex --panes 3")
    if result and isinstance(result, dict) and result.get('status') == 'success':
        print(f"✅ Created Codex session with 3 panes: {result.get('codename')}")
        panes = result.get('data', {}).get('panes', [])
        print(f"   Panes created: {len(panes)}")
        for pane in panes:
            print(f"   - {pane.get('alias')}")
        return result.get('codename')
    else:
        print("❌ Failed to create multi-pane Codex session")
        return None

def test_list_sessions():
    """List all active sessions."""
    print("\n=== Listing all sessions ===")
    result = run_command("pylon list")
    if result and isinstance(result, dict) and result.get('status') == 'success':
        sessions = result.get('sessions', [])
        print(f"Active sessions: {len(sessions)}")
        for session in sessions:
            print(f"  - {session.get('alias')} ({len(session.get('panes', []))} panes)")
        return True
    return False

def cleanup_sessions(*aliases):
    """Clean up test sessions."""
    print("\n=== Cleaning up test sessions ===")
    for alias in aliases:
        if alias:
            result = run_command(f"pylon close {alias}")
            if result and isinstance(result, dict) and result.get('status') == 'success':
                print(f"✅ Closed {alias}")
            else:
                print(f"❌ Failed to close {alias}")

def main():
    """Run all Codex tests."""
    print("🧪 Testing Codex Support in Pylon")
    print("=" * 50)
    
    created_sessions = []
    
    try:
        # Test 1: Create basic Codex session
        session1 = test_codex_create()
        if session1:
            created_sessions.append(session1)
            time.sleep(2)
        
        # Test 2: Add Codex pane to existing window
        if session1:
            test_codex_add(session1)
            time.sleep(2)
        
        # Test 3: Create Codex session with prompt
        session2 = test_codex_with_prompt()
        if session2:
            created_sessions.append(session2)
            time.sleep(2)
        
        # Test 4: Create multi-pane Codex session
        session3 = test_codex_multi_pane()
        if session3:
            created_sessions.append(session3)
            time.sleep(2)
        
        # Test 5: List all sessions
        test_list_sessions()
        
        print("\n" + "=" * 50)
        print("✅ All Codex tests completed!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        sys.exit(1)
    
    finally:
        # Cleanup
        if created_sessions:
            print("\nCleaning up test sessions...")
            time.sleep(2)
            cleanup_sessions(*created_sessions)

if __name__ == "__main__":
    main()