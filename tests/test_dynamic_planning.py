#!/usr/bin/env python3
"""Test script to verify dynamic planning features in orchestrator prompts."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from pylon.utils.prompt_builder import PromptBuilder
from pylon.utils.session_builder import SessionBuilder

def test_requirement_assessment():
    """Test that requirement assessment is properly included."""
    print("Testing Requirement Assessment...")
    
    builder = PromptBuilder()
    prompt = builder.build_orchestrator_prompt('claude-code', 'test_workspace', 'test_workspace_0')
    
    # Check for key phrases that indicate dynamic planning
    checks = {
        'Requirement Assessment': 'REQUIREMENT ASSESSMENT' in prompt,
        'Major vs Minor': 'MAJOR REQUIREMENTS' in prompt and 'MINOR REQUIREMENTS' in prompt,
        'Plan for every major': 'PLAN FOR EVERY MAJOR REQUIREMENT' in prompt,
        'Assess requirement size': 'ASSESS REQUIREMENT SIZE' in prompt,
        'New specification for major': 'NEW REQUIREMENT' in prompt,
        'Team management strategies': 'TEAM MANAGEMENT STRATEGIES' in prompt,
        'When to spawn new agents': 'WHEN TO SPAWN NEW AGENTS' in prompt,
        'When to close agents': 'WHEN TO CLOSE AGENTS' in prompt,
        'Continuous leader': 'CONTINUOUS LEADER' in prompt,
        'Examples of major/minor': 'Add user authentication' in prompt and 'Change button color' in prompt
    }
    
    all_passed = True
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check_name}")
        if not result:
            all_passed = False
    
    return all_passed

def test_team_management():
    """Test that team management strategies are included."""
    print("\nTesting Team Management Strategies...")
    
    builder = PromptBuilder()
    prompt = builder.build_orchestrator_prompt('gemini', 'test_workspace', 'test_workspace_0')
    
    checks = {
        'Spawn for refactoring': 'Refactoring efforts (even if code exists)' in prompt,
        'Close when complete': 'Their major requirement is COMPLETE' in prompt,
        'Team composition patterns': 'TEAM COMPOSITION PATTERNS' in prompt,
        'Refactoring team example': 'Refactoring lead' in prompt and 'Refactoring specialist' in prompt,
        'Bug fix team example': 'Bug investigator' in prompt and 'Bug fixer' in prompt
    }
    
    all_passed = True
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check_name}")
        if not result:
            all_passed = False
    
    return all_passed

def test_specification_updates():
    """Test that specification workflow includes updates for new requirements."""
    print("\nTesting Specification Updates...")
    
    builder = PromptBuilder()
    prompt = builder.build_orchestrator_prompt('codex', 'test_workspace', 'test_workspace_0')
    
    checks = {
        'Updated date tracking': 'Last Updated: $(date)' in prompt,
        'Scope assessment': 'Scope Assessment' in prompt,
        'Complexity rating': 'Complexity: [MAJOR/MINOR]' in prompt,
        'Requirement history': 'History of Major Requirements' in prompt,
        'Current major requirement': 'Current Major Requirement' in prompt
    }
    
    all_passed = True
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check_name}")
        if not result:
            all_passed = False
    
    return all_passed

def test_immediate_actions():
    """Test that immediate actions emphasize assessment."""
    print("\nTesting Immediate Actions...")
    
    builder = PromptBuilder()
    prompt = builder.build_orchestrator_prompt('claude-code', 'test_workspace', 'test_workspace_0')
    
    checks = {
        'Assess first': 'ASSESS the requirement' in prompt,
        'Major or minor decision': 'Is it MAJOR or MINOR?' in prompt,
        'New section for major': 'new section for major requirements' in prompt,
        'Repeat for each': 'REPEAT' in prompt and 'each new major requirement' in prompt
    }
    
    all_passed = True
    for check_name, result in checks.items():
        status = "✓" if result else "✗"
        print(f"  {status} {check_name}")
        if not result:
            all_passed = False
    
    return all_passed

def test_file_based_prompts():
    """Test that Gemini and Codex get file-based prompts with dynamic planning."""
    print("\nTesting File-based Prompts...")
    
    import tempfile
    import os
    from pathlib import Path
    
    # Save current directory
    original_dir = os.getcwd()
    
    try:
        # Create temp directory
        test_dir = Path(tempfile.mkdtemp())
        os.chdir(test_dir)
        
        # Test Gemini
        result = SessionBuilder.build_command(
            session_type='gemini',
            workspace_name='test_workspace',
            agent_name='test_workspace_0'
        )
        
        gemini_file = test_dir / 'GEMINI.md'
        gemini_check = gemini_file.exists()
        if gemini_check:
            with open(gemini_file, 'r') as f:
                content = f.read()
                gemini_has_assessment = 'REQUIREMENT ASSESSMENT' in content
        else:
            gemini_has_assessment = False
        
        # Test Codex
        result = SessionBuilder.build_command(
            session_type='codex',
            workspace_name='test_workspace',
            agent_name='test_workspace_0'
        )
        
        codex_file = test_dir / 'AGENTS.md'
        codex_check = codex_file.exists()
        if codex_check:
            with open(codex_file, 'r') as f:
                content = f.read()
                codex_has_assessment = 'REQUIREMENT ASSESSMENT' in content
        else:
            codex_has_assessment = False
        
        print(f"  {'✓' if gemini_check else '✗'} GEMINI.md created")
        print(f"  {'✓' if gemini_has_assessment else '✗'} GEMINI.md has requirement assessment")
        print(f"  {'✓' if codex_check else '✗'} AGENTS.md created")
        print(f"  {'✓' if codex_has_assessment else '✗'} AGENTS.md has requirement assessment")
        
        return gemini_check and gemini_has_assessment and codex_check and codex_has_assessment
        
    finally:
        # Restore directory
        os.chdir(original_dir)
        # Clean up temp directory
        import shutil
        shutil.rmtree(test_dir)

def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing Dynamic Planning Features")
    print("=" * 60)
    
    tests = [
        test_requirement_assessment,
        test_team_management,
        test_specification_updates,
        test_immediate_actions,
        test_file_based_prompts
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"  ✗ Test failed with error: {e}")
            results.append(False)
    
    print("\n" + "=" * 60)
    if all(results):
        print("✅ All dynamic planning tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())