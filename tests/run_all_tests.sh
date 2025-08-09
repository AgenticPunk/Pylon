#!/bin/bash
# Run all Pylon tests

echo "Running Pylon Test Suite"
echo "========================"
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Track test results
FAILED=0

# Function to run a test
run_test() {
    local test_file=$1
    local test_name=$2
    
    echo "Running: $test_name"
    echo "----------------------------------------"
    
    if python3 "$test_file"; then
        echo -e "${GREEN}✓ $test_name passed${NC}"
    else
        echo -e "${RED}✗ $test_name failed${NC}"
        FAILED=$((FAILED + 1))
    fi
    
    echo ""
}

# Clean up any existing test artifacts
rm -rf .pylon 2>/dev/null

# Run each test
run_test "tests/test_communication_history.py" "Communication History Tests"
run_test "tests/test_infinite_mode.py" "Infinite Mode Tests"
run_test "tests/test_codex_support.py" "Codex Support Tests"

# Clean up test artifacts
rm -rf .pylon 2>/dev/null

# Summary
echo "========================"
if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}All tests passed!${NC}"
    exit 0
else
    echo -e "${RED}$FAILED test(s) failed${NC}"
    exit 1
fi