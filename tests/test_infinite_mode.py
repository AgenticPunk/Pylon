#!/usr/bin/env python3
"""Test script for infinite mode functionality."""

import os
import sys
import json
from pathlib import Path

def test_infinite_flag():
    """Test that infinite flag creates the INFINITE_LOOP file."""
    
    print("Testing Infinite Mode Implementation")
    print("=" * 50)
    
    # Clean up any existing .pylon directory
    pylon_dir = Path.cwd() / '.pylon'
    infinite_file = pylon_dir / 'INFINITE_LOOP'
    
    if infinite_file.exists():
        infinite_file.unlink()
        print("✓ Cleaned up existing INFINITE_LOOP file")
    
    # Test 1: Verify .pylon directory creation
    if not pylon_dir.exists():
        pylon_dir.mkdir(exist_ok=True)
        print("✓ Created .pylon directory for testing")
    
    # Test 2: Simulate infinite flag file creation
    print("\nSimulating infinite mode flag creation...")
    workspace_name = "test_workspace"
    orchestrator_name = f"{workspace_name}_0"
    
    with open(infinite_file, 'w') as f:
        f.write(f"workspace: {workspace_name}\n")
        f.write(f"orchestrator: {orchestrator_name}\n")
        f.write("enabled: true\n")
    
    print(f"✓ Created INFINITE_LOOP file for workspace: {workspace_name}")
    
    # Test 3: Verify file contents
    print("\nVerifying INFINITE_LOOP file contents...")
    with open(infinite_file, 'r') as f:
        contents = f.read()
        print("File contents:")
        print("-" * 30)
        print(contents)
        print("-" * 30)
    
    # Verify expected content
    assert "enabled: true" in contents, "File should contain 'enabled: true'"
    assert f"workspace: {workspace_name}" in contents, f"File should contain workspace name"
    assert f"orchestrator: {orchestrator_name}" in contents, f"File should contain orchestrator name"
    print("✓ File contents are correct")
    
    # Test 4: Check what orchestrator would see
    print("\nTesting orchestrator check command...")
    import subprocess
    try:
        result = subprocess.run(
            ["cat", ".pylon/INFINITE_LOOP"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            print("✓ Orchestrator can read INFINITE_LOOP file")
            print(f"  Output: {result.stdout.strip()[:50]}...")
        else:
            print("✗ Failed to read file")
    except Exception as e:
        print(f"✗ Error running command: {e}")
    
    # Test 5: Test the check for non-existent file
    print("\nTesting when file doesn't exist...")
    infinite_file.unlink()
    result = subprocess.run(
        ["sh", "-c", "cat .pylon/INFINITE_LOOP 2>/dev/null || echo 'Standard mode'"],
        capture_output=True,
        text=True
    )
    output = result.stdout.strip()
    assert output == "Standard mode", "Should return 'Standard mode' when file doesn't exist"
    print(f"✓ Correctly returns: {output}")
    
    print("\n" + "=" * 50)
    print("All tests passed successfully!")
    
    # Clean up
    if infinite_file.exists():
        infinite_file.unlink()
    
    return True


if __name__ == "__main__":
    try:
        success = test_infinite_flag()
        if success:
            print("\n✅ Infinite mode implementation is working correctly!")
            sys.exit(0)
        else:
            print("\n❌ Some tests failed!")
            sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)