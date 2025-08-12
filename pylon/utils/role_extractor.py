"""Role extraction utilities for determining agent roles from prompts."""

import re
from typing import Tuple, Optional

# Common role patterns and their human-readable aliases
ROLE_PATTERNS = {
    # Development roles
    r'(?i)(backend|back-end|api|server)': 'backend-dev',
    r'(?i)(frontend|front-end|ui|react|vue|angular|web)': 'frontend-dev',
    r'(?i)(fullstack|full-stack)': 'fullstack-dev',
    r'(?i)(mobile|ios|android|flutter|react.native)': 'mobile-dev',
    r'(?i)(devops|infrastructure|deployment|ci/cd|pipeline)': 'devops-engineer',
    r'(?i)(database|sql|postgres|mysql|mongodb)': 'database-engineer',
    
    # Design and UX
    r'(?i)(ui|user.interface).*(design|designer)': 'ui-designer',
    r'(?i)(ux|user.experience).*(design|designer)': 'ux-designer',
    r'(?i)(design|designer)': 'designer',
    r'(?i)(product|pm|manager)': 'product-manager',
    
    # Specialized engineering
    r'(?i)(security|cybersecurity|infosec)': 'security-engineer',
    r'(?i)(test|testing|qa|quality)': 'test-engineer',
    r'(?i)(performance|optimization|speed)': 'performance-engineer',
    r'(?i)(data|analytics|etl)': 'data-engineer',
    r'(?i)(ml|machine.learning|ai|artificial)': 'ml-engineer',
    r'(?i)(game|gaming)': 'game-developer',
    r'(?i)(embedded|iot|firmware)': 'embedded-dev',
    
    # Architecture and leadership
    r'(?i)(architect|architecture)': 'architect',
    r'(?i)(lead|principal|senior)': 'tech-lead',
    r'(?i)(manager|management)': 'engineering-manager',
    
    # Specific tasks
    r'(?i)(refactor|refactoring|cleanup)': 'refactoring-expert',
    r'(?i)(debug|debugging|troubleshoot)': 'debug-specialist',
    r'(?i)(review|reviewer)': 'code-reviewer',
    r'(?i)(document|documentation|docs)': 'docs-writer',
    r'(?i)(integration|integrate)': 'integration-dev',
    r'(?i)(api|rest|graphql)': 'api-developer',
    
    # Infrastructure
    r'(?i)(cloud|aws|azure|gcp)': 'cloud-engineer',
    r'(?i)(kubernetes|k8s|docker|container)': 'container-engineer',
    r'(?i)(network|networking)': 'network-engineer',
    r'(?i)(sre|reliability)': 'sre-engineer',
    
    # Default patterns
    r'(?i)orchestrator': 'orchestrator',
    r'(?i)spec-agent': 'spec-agent',
}

# Role descriptions
ROLE_DESCRIPTIONS = {
    'backend-dev': 'Backend API and server-side development',
    'frontend-dev': 'Frontend UI and client-side development',
    'fullstack-dev': 'Full-stack development across all layers',
    'mobile-dev': 'Mobile application development',
    'devops-engineer': 'DevOps, CI/CD, and infrastructure',
    'database-engineer': 'Database design and optimization',
    'ui-designer': 'User interface design and aesthetics',
    'ux-designer': 'User experience design and flow',
    'designer': 'Design and visual creation',
    'product-manager': 'Product strategy and management',
    'security-engineer': 'Security implementation and auditing',
    'test-engineer': 'Testing, QA, and test automation',
    'performance-engineer': 'Performance optimization',
    'data-engineer': 'Data pipelines and analytics',
    'ml-engineer': 'Machine learning and AI',
    'game-developer': 'Game development and mechanics',
    'embedded-dev': 'Embedded systems and IoT',
    'architect': 'System architecture and design',
    'tech-lead': 'Technical leadership',
    'engineering-manager': 'Engineering team management',
    'refactoring-expert': 'Code refactoring and cleanup',
    'debug-specialist': 'Debugging and troubleshooting',
    'code-reviewer': 'Code review and quality',
    'docs-writer': 'Documentation and guides',
    'integration-dev': 'System integration',
    'api-developer': 'API design and development',
    'cloud-engineer': 'Cloud infrastructure',
    'container-engineer': 'Container orchestration',
    'network-engineer': 'Network configuration',
    'sre-engineer': 'Site reliability engineering',
    'orchestrator': 'Team coordination and task delegation',
    'spec-agent': 'Spec-driven development - requirements, design, and task planning',
    'dev-agent': 'General development tasks',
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
    
    # Smart defaults based on agent index if provided
    if agent_name:
        match = re.search(r'_(\d+)$', agent_name)
        if match:
            index = int(match.group(1))
            if index == 0:
                return 'orchestrator', 'Team coordination and task delegation'
            else:
                # Generate meaningful default names based on index
                default_roles = [
                    ('backend-dev', 'Backend development and APIs'),
                    ('frontend-dev', 'Frontend and UI development'),
                    ('database-engineer', 'Database design and optimization'),
                    ('test-engineer', 'Testing and quality assurance'),
                    ('devops-engineer', 'Infrastructure and deployment'),
                    ('api-developer', 'API design and implementation'),
                    ('ui-designer', 'User interface design'),
                    ('integration-dev', 'System integration'),
                    ('security-engineer', 'Security implementation'),
                    ('performance-engineer', 'Performance optimization')
                ]
                # Use index to pick a role (cycle through if index is large)
                role_index = (index - 1) % len(default_roles)
                return default_roles[role_index]
    
    # Final fallback - try to be more specific
    return 'dev-agent', 'Development and implementation tasks'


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