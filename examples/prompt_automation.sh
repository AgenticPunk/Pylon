#!/bin/bash
# Example: Automated development workflow with Pylon

# Create a development team with specialized agents
pylon execute examples/automated_workflow.json

# Wait for sessions to initialize
sleep 2

# Step 1: Generate code
pylon send-prompt code_generator "Create a Python FastAPI application with:
1. User authentication endpoints (register, login, logout)
2. JWT token management
3. SQLAlchemy models for User
4. Pydantic schemas for validation
5. Proper error handling"

# Wait for code generation
sleep 5

# Step 2: Review the generated code
pylon send-prompt code_reviewer "Review the FastAPI code above for:
1. Security vulnerabilities
2. Best practices
3. Performance issues
4. Suggest improvements"

# Step 3: Generate tests
pylon send-prompt test_writer "Write pytest unit tests for the FastAPI application above, including:
1. Test user registration
2. Test login with valid/invalid credentials
3. Test JWT token validation
4. Use fixtures and mock database"

echo "Automated workflow initiated. Check the iTerm2 windows for results."