# Pylon Tests

This directory contains all test scripts for the Pylon CLI tool.

## Test Files

- `test_communication_history.py` - Tests for agent communication history tracking
- `test_infinite_mode.py` - Tests for infinite improvement loop functionality

## Running Tests

From the project root directory:

```bash
# Run all tests
python3 -m pytest tests/

# Run specific test file
python3 tests/test_communication_history.py
python3 tests/test_infinite_mode.py

# Run with verbose output
python3 -m pytest tests/ -v
```

## Test Data

Test artifacts and temporary files are created in:
- `.pylon/` directory (for testing Pylon functionality)
- These are automatically cleaned up after tests complete

## Adding New Tests

When adding new test files:
1. Place them in this `tests/` directory
2. Name them with `test_` prefix
3. Update this README with the new test description
4. Ensure proper cleanup of any test artifacts