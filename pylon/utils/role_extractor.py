"""Role extraction utilities for determining agent roles from prompts."""

import re
from typing import Tuple, Optional

# Common role patterns and their human-readable aliases
ROLE_PATTERNS = {
    # Development roles
    r'(?i)(backend|back-end|api|server|database).*developer': 'backend-developer',
    r'(?i)(frontend|front-end|ui|ux|react|vue|angular).*developer': 'frontend-developer',
    r'(?i)(fullstack|full-stack).*developer': 'fullstack-developer',
    r'(?i)mobile.*developer': 'mobile-developer',
    r'(?i)(devops|infrastructure|deployment|ci/cd)': 'devops-engineer',
    r'(?i)database.*(architect|designer|admin)': 'database-architect',
    
    # Specialized roles
    r'(?i)security.*(engineer|specialist|expert)': 'security-specialist',
    r'(?i)test.*(engineer|specialist|qa)': 'test-engineer',
    r'(?i)(performance|optimization).*(engineer|specialist)': 'performance-engineer',
    r'(?i)data.*(scientist|analyst|engineer)': 'data-specialist',
    r'(?i)(ml|machine learning|ai).*(engineer|specialist)': 'ml-engineer',
    
    # Architecture and design
    r'(?i)(system|software|solution).*architect': 'system-architect',
    r'(?i)(ui|ux|user).*(designer|specialist)': 'ui-ux-designer',
    r'(?i)technical.*lead': 'tech-lead',
    
    # Specific tasks
    r'(?i)(refactor|refactoring).*specialist': 'refactoring-specialist',
    r'(?i)(debug|debugging|bug).*specialist': 'debugging-specialist',
    r'(?i)(review|code review)': 'code-reviewer',
    r'(?i)(document|documentation).*specialist': 'documentation-specialist',
    
    # Infrastructure
    r'(?i)(cloud|aws|azure|gcp).*engineer': 'cloud-engineer',
    r'(?i)(kubernetes|k8s|docker|container)': 'container-specialist',
    r'(?i)network.*engineer': 'network-engineer',
    
    # Default patterns
    r'(?i)orchestrator': 'orchestrator',
    r'(?i)specialist': 'specialist',
    r'(?i)agent': 'agent',
}

# Role descriptions
ROLE_DESCRIPTIONS = {
    'backend-developer': 'Backend API and server-side development',
    'frontend-developer': 'Frontend UI and client-side development',
    'fullstack-developer': 'Full-stack development across frontend and backend',
    'mobile-developer': 'Mobile application development',
    'devops-engineer': 'DevOps, CI/CD, and infrastructure automation',
    'database-architect': 'Database design and optimization',
    'security-specialist': 'Security analysis and implementation',
    'test-engineer': 'Testing, QA, and test automation',
    'performance-engineer': 'Performance optimization and tuning',
    'data-specialist': 'Data analysis and engineering',
    'ml-engineer': 'Machine learning and AI development',
    'system-architect': 'System architecture and design',
    'ui-ux-designer': 'User interface and experience design',
    'tech-lead': 'Technical leadership and architecture decisions',
    'refactoring-specialist': 'Code refactoring and modernization',
    'debugging-specialist': 'Debugging and issue resolution',
    'code-reviewer': 'Code review and quality assurance',
    'documentation-specialist': 'Documentation and technical writing',
    'cloud-engineer': 'Cloud infrastructure and services',
    'container-specialist': 'Container orchestration and management',
    'network-engineer': 'Network configuration and management',
    'orchestrator': 'Team coordination and task delegation',
    'specialist': 'Specialized technical tasks',
    'agent': 'General development tasks',
}


def extract_role_from_prompt(prompt: str, agent_name: str = None) -> Tuple[str, str]:
    """Extract role and description from a prompt or agent name.
    
    Args:
        prompt: The system prompt or task description
        agent_name: Optional agent name (e.g., workspace_0, workspace_1)
    
    Returns:
        Tuple of (human_alias, role_description)
    """
    # Check if it's an orchestrator (ends with _0)
    if agent_name and agent_name.endswith('_0'):
        return 'orchestrator', 'Team coordination and task delegation'
    
    # Convert prompt to lowercase for matching
    prompt_lower = prompt.lower() if prompt else ''
    
    # Try to match role patterns
    for pattern, role_alias in ROLE_PATTERNS.items():
        if re.search(pattern, prompt_lower):
            description = ROLE_DESCRIPTIONS.get(role_alias, 'Specialized tasks')
            return role_alias, description
    
    # Extract from specific task descriptions
    if 'you are' in prompt_lower:
        # Extract text after "you are"
        match = re.search(r'you are (?:a |an |the )?([^.!,\n]+)', prompt_lower)
        if match:
            role_text = match.group(1).strip()
            # Clean up the role text
            role_alias = role_text.replace(' ', '-').replace('_', '-')
            # Limit length and clean
            role_alias = re.sub(r'[^a-z0-9-]', '', role_alias)[:30]
            if role_alias:
                return role_alias, role_text.title()
    
    # Try to extract from task assignments
    if 'task' in prompt_lower or 'implement' in prompt_lower or 'build' in prompt_lower:
        # Look for specific task keywords
        if 'authentication' in prompt_lower or 'auth' in prompt_lower:
            return 'auth-specialist', 'Authentication system implementation'
        elif 'payment' in prompt_lower or 'billing' in prompt_lower:
            return 'payment-specialist', 'Payment and billing systems'
        elif 'search' in prompt_lower:
            return 'search-specialist', 'Search functionality implementation'
        elif 'notification' in prompt_lower:
            return 'notification-specialist', 'Notification system implementation'
        elif 'analytics' in prompt_lower:
            return 'analytics-specialist', 'Analytics and reporting'
        elif 'migration' in prompt_lower:
            return 'migration-specialist', 'Data and system migration'
    
    # Default based on agent index if provided
    if agent_name:
        match = re.search(r'_(\d+)$', agent_name)
        if match:
            index = int(match.group(1))
            if index == 0:
                return 'orchestrator', 'Team coordination and task delegation'
            else:
                return f'specialist-{index}', f'Specialist for assigned tasks'
    
    # Final fallback
    return 'specialist', 'General development tasks'


def suggest_role_from_command(command: str) -> Tuple[Optional[str], Optional[str]]:
    """Suggest a role based on the command being executed.
    
    Args:
        command: The command string (e.g., 'claude --dangerously-skip-permissions')
    
    Returns:
        Tuple of (human_alias, role_description) or (None, None)
    """
    command_lower = command.lower() if command else ''
    
    # Check for specific CLI tools
    if 'claude' in command_lower:
        return None, None  # Will be determined by prompt
    elif 'gemini' in command_lower:
        return 'gemini-agent', 'Gemini AI assistant'
    elif 'codex' in command_lower:
        return 'codex-agent', 'Codex AI assistant'
    elif 'python' in command_lower:
        return 'python-runner', 'Python script execution'
    elif 'node' in command_lower or 'npm' in command_lower:
        return 'node-runner', 'Node.js execution'
    elif 'docker' in command_lower:
        return 'docker-operator', 'Docker container management'
    elif 'kubectl' in command_lower:
        return 'k8s-operator', 'Kubernetes management'
    
    return None, None


def normalize_alias(alias: str) -> str:
    """Normalize an alias to be URL-safe and consistent.
    
    Args:
        alias: The raw alias string
    
    Returns:
        Normalized alias
    """
    # Convert to lowercase
    alias = alias.lower()
    # Replace spaces and underscores with hyphens
    alias = re.sub(r'[\s_]+', '-', alias)
    # Remove non-alphanumeric characters except hyphens
    alias = re.sub(r'[^a-z0-9-]', '', alias)
    # Remove multiple consecutive hyphens
    alias = re.sub(r'-+', '-', alias)
    # Remove leading/trailing hyphens
    alias = alias.strip('-')
    # Limit length
    alias = alias[:50]
    
    return alias if alias else 'agent'