"""SQLite database manager for tracking iTerm2 sessions."""

import sqlite3
import os
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

class DatabaseManager:
    """Manages SQLite database for session tracking."""
    
    def __init__(self):
        # Store database in user's home directory
        self.db_path = Path.home() / '.pylon' / 'sessions.db'
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
    
    def _init_db(self):
        """Initialize database tables."""
        with sqlite3.connect(self.db_path) as conn:
            # Create workspaces table first
            conn.execute('''
                CREATE TABLE IF NOT EXISTS workspaces (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    workspace_id TEXT UNIQUE NOT NULL,
                    workspace_name TEXT UNIQUE NOT NULL,
                    orchestrator_agent TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active'
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS windows (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    window_id TEXT UNIQUE NOT NULL,
                    alias TEXT UNIQUE NOT NULL,
                    workspace_id TEXT,
                    workspace_name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active',
                    FOREIGN KEY (workspace_id) REFERENCES workspaces(workspace_id)
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS panes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pane_id TEXT UNIQUE NOT NULL,
                    window_id TEXT NOT NULL,
                    tab_id TEXT NOT NULL,
                    alias TEXT UNIQUE NOT NULL,
                    human_alias TEXT,
                    role_description TEXT,
                    pane_index INTEGER NOT NULL,
                    command TEXT,
                    pwd TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active',
                    watch_enabled BOOLEAN DEFAULT 0,
                    last_activity TIMESTAMP,
                    max_turns INTEGER DEFAULT 0,
                    current_turn_count INTEGER DEFAULT 0,
                    max_hours REAL DEFAULT 0,
                    watch_start_time TIMESTAMP,
                    agent_id TEXT,
                    agent_directory TEXT,
                    FOREIGN KEY (window_id) REFERENCES windows(window_id)
                )
            ''')
            
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_panes_window_id ON panes(window_id)
            ''')
            
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_panes_alias ON panes(alias)
            ''')
            
            # Add migration for existing databases
            # Check if columns exist and add them if needed
            cursor = conn.execute("PRAGMA table_info(panes)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'auto_continue_enabled' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN auto_continue_enabled BOOLEAN DEFAULT 0')
            
            if 'last_activity' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN last_activity TIMESTAMP')
            
            if 'max_turns' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN max_turns INTEGER DEFAULT 0')
            
            if 'current_turn_count' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN current_turn_count INTEGER DEFAULT 0')
            
            if 'max_hours' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN max_hours REAL DEFAULT 0')
            
            if 'auto_continue_start_time' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN auto_continue_start_time TIMESTAMP')
            
            if 'agent_id' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN agent_id TEXT')
            
            if 'agent_directory' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN agent_directory TEXT')
            
            if 'human_alias' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN human_alias TEXT')
            
            if 'role_description' not in columns:
                conn.execute('ALTER TABLE panes ADD COLUMN role_description TEXT')
            
            # Create index for human_alias after ensuring the column exists
            conn.execute('''
                CREATE INDEX IF NOT EXISTS idx_panes_human_alias ON panes(human_alias)
            ''')
    
    def get_next_window_number(self) -> int:
        """Get the next available window number for alias."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if there are any active windows
            active_count = conn.execute(
                "SELECT COUNT(*) FROM windows WHERE status = 'active'"
            ).fetchone()[0]
            
            if active_count == 0:
                # No active windows, start from 0
                return 0
            else:
                # Find the smallest available number
                existing_numbers = conn.execute(
                    "SELECT CAST(SUBSTR(alias, 7) AS INTEGER) as num FROM windows WHERE alias LIKE 'agent_%' AND status = 'active' ORDER BY num"
                ).fetchall()
                
                # Find first gap or use next number
                for i, row in enumerate(existing_numbers):
                    if row[0] != i:
                        return i
                
                return len(existing_numbers)
    
    def create_or_get_workspace(self, workspace_name: str, workspace_id: str) -> str:
        """Create or get a workspace with consistent ID handling."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if workspaces table exists
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
            if not cursor.fetchone():
                # Create the workspaces table
                conn.execute('''
                    CREATE TABLE workspaces (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        workspace_id TEXT UNIQUE NOT NULL,
                        workspace_name TEXT UNIQUE NOT NULL,
                        orchestrator_agent TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        status TEXT DEFAULT 'active'
                    )
                ''')
                conn.commit()
            
            # Check if workspace exists with this name
            existing = conn.execute(
                "SELECT workspace_id FROM workspaces WHERE workspace_name = ? AND status = 'active'",
                (workspace_name,)
            ).fetchone()
            
            if existing:
                # Return the existing workspace ID to maintain consistency
                return existing[0]
            
            # Check if this workspace_id is already used
            id_exists = conn.execute(
                "SELECT workspace_name FROM workspaces WHERE workspace_id = ? AND status = 'active'",
                (workspace_id,)
            ).fetchone()
            
            if id_exists:
                # If ID exists but with different name, generate new ID
                import uuid
                workspace_id = str(uuid.uuid4())[:8]
            
            # Clean up any closed workspaces with same name
            conn.execute(
                "DELETE FROM workspaces WHERE workspace_name = ? AND status = 'closed'",
                (workspace_name,)
            )
            
            # Create new workspace
            try:
                conn.execute(
                    "INSERT INTO workspaces (workspace_id, workspace_name, orchestrator_agent) VALUES (?, ?, ?)",
                    (workspace_id, workspace_name, f"{workspace_name}_0")
                )
            except sqlite3.IntegrityError:
                # If there's still a conflict, try to get the existing workspace
                existing = conn.execute(
                    "SELECT workspace_id FROM workspaces WHERE workspace_name = ?",
                    (workspace_name,)
                ).fetchone()
                if existing:
                    return existing[0]
                # If not, try with a new ID
                import uuid
                new_id = str(uuid.uuid4())[:8]
                conn.execute(
                    "INSERT INTO workspaces (workspace_id, workspace_name, orchestrator_agent) VALUES (?, ?, ?)",
                    (new_id, workspace_name, f"{workspace_name}_0")
                )
                return new_id
                
            return workspace_id
    
    def create_window(self, window_id: str, custom_alias: Optional[str] = None, workspace_id: Optional[str] = None, workspace_name: Optional[str] = None) -> str:
        """Create a new window record and return its alias."""
        # Ensure columns exist (migration)
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("PRAGMA table_info(windows)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'workspace_id' not in columns:
                conn.execute('ALTER TABLE windows ADD COLUMN workspace_id TEXT')
            if 'workspace_name' not in columns:
                conn.execute('ALTER TABLE windows ADD COLUMN workspace_name TEXT')
            conn.commit()
        with sqlite3.connect(self.db_path) as conn:
            if custom_alias:
                # Check if custom alias already exists and is active
                existing = conn.execute(
                    "SELECT COUNT(*) FROM windows WHERE alias = ? AND status = 'active'",
                    (custom_alias,)
                ).fetchone()[0]
                
                if existing > 0:
                    raise ValueError(f"Window alias '{custom_alias}' is already in use")
                
                # Check if alias exists but is closed - if so, delete the old record
                closed_exists = conn.execute(
                    "SELECT COUNT(*) FROM windows WHERE alias = ? AND status = 'closed'",
                    (custom_alias,)
                ).fetchone()[0]
                
                if closed_exists > 0:
                    # First get the window_id of the closed window
                    old_window_id = conn.execute(
                        "SELECT window_id FROM windows WHERE alias = ? AND status = 'closed'",
                        (custom_alias,)
                    ).fetchone()[0]
                    
                    # Delete old panes associated with this window
                    conn.execute("DELETE FROM panes WHERE window_id = ?", (old_window_id,))
                    
                    # Delete the old window record
                    conn.execute("DELETE FROM windows WHERE alias = ? AND status = 'closed'", (custom_alias,))
                
                alias = custom_alias
            else:
                window_num = self.get_next_window_number()
                alias = f"agent_{window_num}"
                
                # Check if this auto-generated alias exists but is closed
                closed_exists = conn.execute(
                    "SELECT COUNT(*) FROM windows WHERE alias = ? AND status = 'closed'",
                    (alias,)
                ).fetchone()[0]
                
                if closed_exists > 0:
                    # First get the window_id of the closed window
                    old_window_id = conn.execute(
                        "SELECT window_id FROM windows WHERE alias = ? AND status = 'closed'",
                        (alias,)
                    ).fetchone()[0]
                    
                    # Delete old panes associated with this window
                    conn.execute("DELETE FROM panes WHERE window_id = ?", (old_window_id,))
                    
                    # Delete the old window record
                    conn.execute("DELETE FROM windows WHERE alias = ? AND status = 'closed'", (alias,))
            
            conn.execute(
                "INSERT INTO windows (window_id, alias, workspace_id, workspace_name) VALUES (?, ?, ?, ?)",
                (window_id, alias, workspace_id, workspace_name)
            )
        
        return alias
    
    def get_workspace_id(self, window_alias: str) -> Optional[str]:
        """Get the workspace ID for a window."""
        with sqlite3.connect(self.db_path) as conn:
            # First ensure the column exists (migration)
            cursor = conn.execute("PRAGMA table_info(windows)")
            columns = [row[1] for row in cursor.fetchall()]
            
            if 'workspace_id' not in columns:
                # Add the column if it doesn't exist
                conn.execute('ALTER TABLE windows ADD COLUMN workspace_id TEXT')
                conn.commit()
            
            result = conn.execute(
                "SELECT workspace_id FROM windows WHERE alias = ? AND status = 'active'",
                (window_alias,)
            ).fetchone()
            return result[0] if result and result[0] else None
    
    def get_workspace_info(self, workspace_name: str) -> Optional[Dict]:
        """Get workspace information."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if workspaces table exists
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
            if not cursor.fetchone():
                return None
            
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT * FROM workspaces WHERE workspace_name = ? AND status = 'active'",
                (workspace_name,)
            ).fetchone()
            return dict(result) if result else None
    
    def get_workspace_windows(self, workspace_id: str) -> List[Dict]:
        """Get all windows in a workspace."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            results = conn.execute(
                "SELECT * FROM windows WHERE workspace_id = ? AND status = 'active'",
                (workspace_id,)
            ).fetchall()
            return [dict(row) for row in results]
    
    def get_panes_by_window(self, window_alias: str) -> List[Dict]:
        """Get all panes in a window."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Get window_id first
            window_info = conn.execute(
                "SELECT window_id FROM windows WHERE alias = ? AND status = 'active'",
                (window_alias,)
            ).fetchone()
            
            if not window_info:
                return []
            
            results = conn.execute(
                "SELECT * FROM panes WHERE window_id = ? ORDER BY pane_index",
                (window_info['window_id'],)
            ).fetchall()
            return [dict(row) for row in results]
    
    def get_window_by_id(self, window_id: str) -> Optional[Dict]:
        """Get window info by window_id."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT * FROM windows WHERE window_id = ? AND status = 'active'",
                (window_id,)
            ).fetchone()
            return dict(result) if result else None
    
    def get_workspace_agents(self, workspace_id: str) -> List[Dict]:
        """Get all agents (panes) in a workspace across all windows."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            results = conn.execute(
                '''
                SELECT p.*, w.workspace_id, w.workspace_name 
                FROM panes p
                JOIN windows w ON p.window_id = w.window_id
                WHERE w.workspace_id = ? AND p.status = 'active'
                ORDER BY p.alias
                ''',
                (workspace_id,)
            ).fetchall()
            return [dict(row) for row in results]
    
    def _generate_role_variations(self, base_alias: str) -> List[str]:
        """Generate meaningful variations of a role alias.
        
        Args:
            base_alias: The base human alias (e.g., 'backend-dev')
            
        Returns:
            List of variations to try
        """
        variations = []
        
        # Role-specific variations
        if 'backend' in base_alias or 'api' in base_alias:
            variations.extend([
                'backend-lead', 'api-specialist', 'server-dev', 
                'backend-architect', 'api-engineer', 'backend-expert'
            ])
        elif 'frontend' in base_alias or 'ui' in base_alias:
            variations.extend([
                'frontend-lead', 'ui-specialist', 'web-dev',
                'frontend-architect', 'ui-engineer', 'frontend-expert'
            ])
        elif 'database' in base_alias or 'db' in base_alias:
            variations.extend([
                'database-lead', 'db-specialist', 'data-architect',
                'database-admin', 'db-engineer', 'data-expert'
            ])
        elif 'test' in base_alias or 'qa' in base_alias:
            variations.extend([
                'test-lead', 'qa-specialist', 'test-architect',
                'qa-engineer', 'test-expert', 'quality-engineer'
            ])
        elif 'devops' in base_alias:
            variations.extend([
                'devops-lead', 'infrastructure-dev', 'platform-engineer',
                'devops-architect', 'sre-engineer', 'deployment-specialist'
            ])
        elif 'security' in base_alias:
            variations.extend([
                'security-lead', 'security-architect', 'infosec-specialist',
                'security-analyst', 'security-auditor', 'security-expert'
            ])
        elif 'debug' in base_alias:
            variations.extend([
                'debug-lead', 'troubleshooting-expert', 'bug-hunter',
                'debug-analyst', 'issue-resolver', 'problem-solver'
            ])
        elif 'refactor' in base_alias:
            variations.extend([
                'refactoring-lead', 'code-optimizer', 'cleanup-specialist',
                'refactoring-architect', 'code-improver', 'tech-debt-resolver'
            ])
        elif 'orchestrator' in base_alias:
            # Orchestrator should remain unique - no variations
            return []
        elif 'spec-agent' in base_alias:
            # Spec-agent should remain unique - no variations
            return []
        else:
            # Generic variations for other roles
            variations.extend([
                f'{base_alias}-lead', f'{base_alias}-specialist', 
                f'{base_alias}-expert', f'{base_alias}-architect',
                f'{base_alias}-engineer', f'{base_alias}-senior'
            ])
        
        # Add some generic alternatives that work for most roles
        if 'dev' in base_alias:
            variations.extend(['implementation-specialist', 'code-specialist', 'feature-developer'])
        if 'engineer' in base_alias:
            variations.extend(['technical-specialist', 'implementation-expert', 'solution-architect'])
            
        return variations
    
    def create_pane(self, pane_info: Dict, window_alias: str, pane_index: int, 
                    custom_alias: Optional[str] = None, agent_id: Optional[str] = None,
                    agent_directory: Optional[str] = None, human_alias: Optional[str] = None,
                    role_description: Optional[str] = None) -> str:
        """Create a new pane record and return its alias."""
        with sqlite3.connect(self.db_path) as conn:
            if custom_alias:
                # Check if custom alias already exists and is active
                existing = conn.execute(
                    "SELECT COUNT(*) FROM panes WHERE alias = ? AND status = 'active'",
                    (custom_alias,)
                ).fetchone()[0]
                
                if existing > 0:
                    raise ValueError(f"Pane alias '{custom_alias}' is already in use")
                
                # Check if alias exists but is closed - if so, delete the old record
                closed_exists = conn.execute(
                    "SELECT COUNT(*) FROM panes WHERE alias = ? AND status = 'closed'",
                    (custom_alias,)
                ).fetchone()[0]
                
                if closed_exists > 0:
                    # Delete old closed records with this alias
                    conn.execute("DELETE FROM panes WHERE alias = ? AND status = 'closed'", (custom_alias,))
                
                pane_alias = custom_alias
            else:
                pane_alias = f"{window_alias}_{pane_index}"
                
                # Check if auto-generated alias already exists
                existing = conn.execute(
                    "SELECT COUNT(*) FROM panes WHERE alias = ? AND status = 'active'",
                    (pane_alias,)
                ).fetchone()[0]
                
                if existing > 0:
                    # Find a unique alias by incrementing the index
                    original_index = pane_index
                    while existing > 0:
                        pane_index += 1
                        pane_alias = f"{window_alias}_{pane_index}"
                        existing = conn.execute(
                            "SELECT COUNT(*) FROM panes WHERE alias = ? AND status = 'active'",
                            (pane_alias,)
                        ).fetchone()[0]
                
                # Clean up any closed records with this alias
                conn.execute("DELETE FROM panes WHERE alias = ? AND status = 'closed'", (pane_alias,))
            
            # For orchestrator (_0), always use 'orchestrator' as the alias
            if pane_alias.endswith('_0'):
                human_alias = 'orchestrator'
                if not role_description:
                    role_description = 'Workspace orchestrator - manages all agents and coordinates work'
            
            # Check if human_alias is unique if provided
            if human_alias:
                # Skip uniqueness check for orchestrator (there should only be one)
                if human_alias != 'orchestrator':
                    existing_human = conn.execute(
                        "SELECT COUNT(*) FROM panes WHERE human_alias = ? AND status = 'active'",
                        (human_alias,)
                    ).fetchone()[0]
                    
                    if existing_human > 0:
                        # If human alias exists, generate a meaningful variation
                        base_alias = human_alias
                        
                        # Generate role variations based on the base role
                        role_variations = self._generate_role_variations(base_alias)
                        
                        # Try each variation until we find an unused one
                        for variation in role_variations:
                            existing_human = conn.execute(
                                "SELECT COUNT(*) FROM panes WHERE human_alias = ? AND status = 'active'",
                                (variation,)
                            ).fetchone()[0]
                            if existing_human == 0:
                                human_alias = variation
                                break
                        else:
                            # If all variations are taken, use a team-based suffix
                            counter = 2
                            while existing_human > 0:
                                team_alias = f"{base_alias}-team{counter}"
                                existing_human = conn.execute(
                                    "SELECT COUNT(*) FROM panes WHERE human_alias = ? AND status = 'active'",
                                    (team_alias,)
                                ).fetchone()[0]
                                if existing_human == 0:
                                    human_alias = team_alias
                                    break
                                counter += 1
            
            conn.execute(
                """INSERT INTO panes 
                   (pane_id, window_id, tab_id, alias, human_alias, role_description, 
                    pane_index, command, pwd, agent_id, agent_directory) 
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (pane_info['pane_id'], pane_info['window_id'], pane_info['tab_id'],
                 pane_alias, human_alias, role_description, pane_index, 
                 pane_info['command'], pane_info['pwd'], agent_id, agent_directory)
            )
        
        return pane_alias
    
    def get_pane_by_alias(self, alias: str) -> Optional[Dict]:
        """Get pane information by technical or human alias, with support for alias@workspace format."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Check if it's in the new format: alias@workspace
            if '@' in alias:
                agent_alias, workspace_name = alias.split('@', 1)
                
                # First find the workspace's window
                window_result = conn.execute(
                    "SELECT * FROM windows WHERE (alias = ? OR workspace_name = ?) AND status = 'active'",
                    (workspace_name, workspace_name)
                ).fetchone()
                
                if not window_result:
                    return None
                
                window_id = window_result['window_id']
                
                # Now find the pane within this workspace by human alias
                result = conn.execute(
                    "SELECT * FROM panes WHERE human_alias = ? AND window_id = ? AND status = 'active'",
                    (agent_alias, window_id)
                ).fetchone()
                
                # If not found by human alias, try finding orchestrator
                if not result and agent_alias == 'orchestrator':
                    result = conn.execute(
                        "SELECT * FROM panes WHERE alias LIKE ? AND window_id = ? AND status = 'active'",
                        (f"{workspace_name}_0", window_id)
                    ).fetchone()
                
                if result:
                    return dict(result)
                return None
            
            # Legacy format: try technical alias first
            result = conn.execute(
                "SELECT * FROM panes WHERE alias = ? AND status = 'active'",
                (alias,)
            ).fetchone()
            
            # If not found, try human alias (but this could match across workspaces - deprecated)
            if not result:
                result = conn.execute(
                    "SELECT * FROM panes WHERE human_alias = ? AND status = 'active'",
                    (alias,)
                ).fetchone()
            
            if result:
                return dict(result)
            return None
    
    def get_window_by_alias(self, alias: str) -> Optional[Dict]:
        """Get window information by alias."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                "SELECT * FROM windows WHERE alias = ? AND status = 'active'",
                (alias,)
            ).fetchone()
            
            if result:
                return dict(result)
            return None
    
    def mark_pane_closed(self, alias: str):
        """Mark a pane as closed."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE panes SET status = 'closed' WHERE alias = ?",
                (alias,)
            )
    
    def mark_window_closed(self, window_id: str):
        """Mark a window and all its panes as closed."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE windows SET status = 'closed' WHERE window_id = ?",
                (window_id,)
            )
            conn.execute(
                "UPDATE panes SET status = 'closed' WHERE window_id = ?",
                (window_id,)
            )
    
    def get_active_sessions(self) -> List[Dict]:
        """Get all active sessions."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            windows = conn.execute(
                "SELECT * FROM windows WHERE status = 'active' ORDER BY created_at DESC"
            ).fetchall()
            
            sessions = []
            for window in windows:
                window_dict = dict(window)
                panes = conn.execute(
                    "SELECT * FROM panes WHERE window_id = ? AND status = 'active' ORDER BY pane_index",
                    (window['window_id'],)
                ).fetchall()
                window_dict['panes'] = [dict(pane) for pane in panes]
                sessions.append(window_dict)
            
            return sessions
    
    def sync_with_iterm(self, active_session_ids: List[str]):
        """Sync database with actual iTerm2 sessions."""
        with sqlite3.connect(self.db_path) as conn:
            # Mark sessions as closed if they're not in the active list
            placeholders = ','.join('?' * len(active_session_ids))
            if active_session_ids:
                conn.execute(
                    f"UPDATE panes SET status = 'closed' WHERE pane_id NOT IN ({placeholders}) AND status = 'active'",
                    active_session_ids
                )
            else:
                conn.execute(
                    "UPDATE panes SET status = 'closed' WHERE status = 'active'"
                )
            
            # Update window status based on pane status
            conn.execute('''
                UPDATE windows SET status = 'closed' 
                WHERE window_id NOT IN (
                    SELECT DISTINCT window_id FROM panes WHERE status = 'active'
                ) AND status = 'active'
            ''')
    
    def set_watch_status(self, alias: str, enabled: bool, max_turns: int = 0, max_hours: float = 0) -> bool:
        """Set watch status for a pane."""
        with sqlite3.connect(self.db_path) as conn:
            # Reset turn count and set start time when enabling watch
            if enabled:
                result = conn.execute(
                    """UPDATE panes SET watch_enabled = ?, max_turns = ?, current_turn_count = 0, 
                       max_hours = ?, watch_start_time = CURRENT_TIMESTAMP 
                       WHERE alias = ? AND status = 'active'""",
                    (1 if enabled else 0, max_turns, max_hours, alias)
                )
            else:
                result = conn.execute(
                    "UPDATE panes SET watch_enabled = ? WHERE alias = ? AND status = 'active'",
                    (0, alias)
                )
            return result.rowcount > 0
    
    def update_last_activity(self, alias: str):
        """Update last activity timestamp for a pane."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE panes SET last_activity = CURRENT_TIMESTAMP WHERE alias = ? AND status = 'active'",
                (alias,)
            )
    
    def get_watched_panes(self) -> List[Dict]:
        """Get all panes with watch enabled."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            results = conn.execute(
                "SELECT * FROM panes WHERE watch_enabled = 1 AND status = 'active'"
            ).fetchall()
            return [dict(row) for row in results]
    
    def get_watch_info(self, alias: str) -> Optional[Dict]:
        """Get watch information for a pane."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            result = conn.execute(
                """SELECT watch_enabled, max_turns, current_turn_count, max_hours, watch_start_time 
                   FROM panes WHERE alias = ? AND status = 'active'""",
                (alias,)
            ).fetchone()
            if result:
                return dict(result)
            return None
    
    def increment_turn_count(self, alias: str) -> int:
        """Increment turn count for a pane and return the new count."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE panes SET current_turn_count = current_turn_count + 1 WHERE alias = ? AND status = 'active'",
                (alias,)
            )
            result = conn.execute(
                "SELECT current_turn_count FROM panes WHERE alias = ? AND status = 'active'",
                (alias,)
            ).fetchone()
            return result[0] if result else 0
    
    def get_active_workspaces(self) -> List[Dict]:
        """Get all active workspaces with their windows and agents."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # Check if workspaces table exists
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
            if not cursor.fetchone():
                # Workspaces table doesn't exist yet
                return []
            
            # Get all active workspaces
            workspaces = conn.execute(
                "SELECT * FROM workspaces WHERE status = 'active'"
            ).fetchall()
            
            result = []
            for ws in workspaces:
                ws_dict = dict(ws)
                # Add 'workspace' key for consistency
                ws_dict['workspace'] = ws_dict.get('workspace_name')
                
                # Get windows for this workspace
                windows = conn.execute(
                    "SELECT * FROM windows WHERE workspace_id = ? AND status = 'active'",
                    (ws['workspace_id'],)
                ).fetchall()
                
                ws_dict['windows'] = {}
                
                for window in windows:
                    window_dict = dict(window)
                    
                    # Get panes (agents) for this window
                    panes = conn.execute(
                        "SELECT * FROM panes WHERE window_id = ? AND status = 'active' ORDER BY pane_index",
                        (window['window_id'],)
                    ).fetchall()
                    
                    window_dict['agents'] = []
                    for pane in panes:
                        # Convert Row to dict for easier access
                        pane_dict = dict(pane)
                        agent_info = {
                            'name': pane_dict['alias'],
                            'role': 'orchestrator' if pane_dict['alias'].endswith('_0') else 'agent',
                            'pane_id': pane_dict['pane_id'],
                            'command': pane_dict['command'],
                            'pwd': pane_dict['pwd'],
                            'watch': bool(pane_dict.get('watch_enabled', False)),
                            'pane_index': pane_dict['pane_index']
                        }
                        window_dict['agents'].append(agent_info)
                    
                    ws_dict['windows'][window['alias']] = window_dict
                
                result.append(ws_dict)
            
            return result
    
    def mark_workspace_closed(self, workspace_id: str):
        """Mark a workspace as closed."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE workspaces SET status = 'closed' WHERE workspace_id = ?",
                (workspace_id,)
            )
    
    def update_pane_human_alias(self, pane_alias: str, human_alias: str, role_description: Optional[str] = None) -> bool:
        """Update the human-readable alias for a pane."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if human_alias is unique
            existing = conn.execute(
                "SELECT COUNT(*) FROM panes WHERE human_alias = ? AND alias != ? AND status = 'active'",
                (human_alias, pane_alias)
            ).fetchone()[0]
            
            if existing > 0:
                return False
            
            if role_description:
                result = conn.execute(
                    "UPDATE panes SET human_alias = ?, role_description = ? WHERE alias = ? AND status = 'active'",
                    (human_alias, role_description, pane_alias)
                )
            else:
                result = conn.execute(
                    "UPDATE panes SET human_alias = ? WHERE alias = ? AND status = 'active'",
                    (human_alias, pane_alias)
                )
            return result.rowcount > 0
    
    def cleanup_empty_workspaces(self):
        """Clean up workspaces with no active windows or agents."""
        with sqlite3.connect(self.db_path) as conn:
            # Check if workspaces table exists
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='workspaces'")
            if not cursor.fetchone():
                return
            
            # Find workspaces with no active windows
            empty_workspaces = conn.execute("""
                SELECT workspace_id FROM workspaces 
                WHERE status = 'active' 
                AND workspace_id NOT IN (
                    SELECT DISTINCT workspace_id FROM windows WHERE status = 'active'
                )
            """).fetchall()
            
            # Mark them as closed
            for (workspace_id,) in empty_workspaces:
                conn.execute(
                    "UPDATE workspaces SET status = 'closed' WHERE workspace_id = ?",
                    (workspace_id,)
                )