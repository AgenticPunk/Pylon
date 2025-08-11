"""Layout manager for workspace windows and panes."""

import iterm2
from typing import List, Dict, Tuple, Optional
from pylon.utils.db_manager import DatabaseManager


class LayoutManager:
    """Manages the layout of panes within workspace windows."""
    
    # Layout constraints
    MAX_AGENTS_PER_WINDOW = 10  # 1 orchestrator + 10 agents = 11 total panes
    ORCHESTRATOR_INDEX = 0
    SINGLE_ROW_MAX = 6  # Use single row if <= 6 total panes (including orchestrator)
    
    @classmethod
    def calculate_layout_for_window(cls, total_panes: int) -> Dict:
        """Calculate the layout configuration for a window.
        
        Args:
            total_panes: Total number of panes including orchestrator
            
        Returns:
            Dict with layout configuration
        """
        if total_panes <= 0:
            raise ValueError("Window must have at least one pane")
        
        # Single pane (orchestrator only)
        if total_panes == 1:
            return {
                'layout': 'single',
                'orchestrator': {'position': 'full', 'width': 1.0, 'height': 1.0},
                'agents': []
            }
        
        # Single row layout (2-6 panes total)
        if total_panes <= cls.SINGLE_ROW_MAX:
            # Orchestrator takes left column, agents share remaining columns
            agent_count = total_panes - 1
            return {
                'layout': 'single_row',
                'orchestrator': {'position': 'left', 'width': 1.0 / total_panes, 'height': 1.0},
                'agents': [
                    {'row': 0, 'col': i + 1, 'width': 1.0 / total_panes, 'height': 1.0}
                    for i in range(agent_count)
                ]
            }
        
        # Two-row layout (7-11 panes total)
        # Orchestrator full height on left, agents in 2 rows x 5 columns grid
        agent_count = total_panes - 1
        agents_per_row = 5
        
        # Calculate how many agents in each row
        row1_agents = min(agent_count, agents_per_row)
        row2_agents = max(0, agent_count - agents_per_row)
        
        agents_layout = []
        
        # First row of agents
        for i in range(row1_agents):
            agents_layout.append({
                'row': 0,
                'col': i,
                'width': 1.0 / agents_per_row,
                'height': 0.5
            })
        
        # Second row of agents
        for i in range(row2_agents):
            agents_layout.append({
                'row': 1,
                'col': i,
                'width': 1.0 / agents_per_row,
                'height': 0.5
            })
        
        return {
            'layout': 'two_row',
            'orchestrator': {'position': 'left', 'width': 1.0 / 6, 'height': 1.0},
            'agents': agents_layout
        }
    
    @classmethod
    def should_create_new_window(cls, current_pane_count: int) -> bool:
        """Determine if a new window should be created for the next agent.
        
        Args:
            current_pane_count: Current number of panes in the window
            
        Returns:
            True if a new window should be created
        """
        # Maximum is orchestrator + 10 agents = 11 panes
        return current_pane_count >= (cls.MAX_AGENTS_PER_WINDOW + 1)
    
    @classmethod
    def get_workspace_window_for_new_agent(cls, workspace_name: str) -> Tuple[str, bool]:
        """Get the window to add the next agent to, or determine if new window needed.
        
        Args:
            workspace_name: Name of the workspace
            
        Returns:
            Tuple of (window_alias, should_create_new_window)
        """
        db = DatabaseManager()
        
        # Get workspace info
        workspace_info = db.get_workspace_info(workspace_name)
        if not workspace_info:
            # Workspace doesn't exist, will be created with first window
            return (workspace_name, False)
        
        # Get all windows in workspace
        windows = db.get_workspace_windows(workspace_info['workspace_id'])
        
        if not windows:
            # No windows yet, use workspace name for first window
            return (workspace_name, False)
        
        # Find a window with capacity
        for window in windows:
            # Count panes in this window
            panes = db.get_panes_by_window(window['alias'])
            active_panes = [p for p in panes if p['status'] == 'active']
            
            if len(active_panes) <= cls.MAX_AGENTS_PER_WINDOW:
                # This window has capacity
                return (window['alias'], False)
        
        # All windows are full, need to create a new one
        # Generate a name for the new window
        window_index = len(windows)
        new_window_name = f"{workspace_name}_window_{window_index}"
        return (new_window_name, True)
    
    @classmethod
    async def apply_layout_to_window(cls, connection, window, layout_config: Dict):
        """Apply a layout configuration to a window.
        
        This reorganizes existing panes according to the layout rules.
        
        Args:
            connection: iTerm2 connection
            window: iTerm2 window object
            layout_config: Layout configuration from calculate_layout_for_window
        """
        # Get current tab
        tab = window.current_tab
        if not tab:
            return
        
        sessions = list(tab.sessions)
        if not sessions:
            return
        
        # For now, we rely on iTerm2's automatic layout
        # In the future, we could use iTerm2's arrangement features
        # to precisely position panes according to our layout rules
        
        # The key insight is that:
        # - First pane (orchestrator) should be kept on the left
        # - Additional panes are added by splitting
        # - iTerm2 will automatically adjust the layout
        
        # TODO: Implement precise layout control using iTerm2 arrangements
        pass
    
    @classmethod
    def get_agent_position_in_workspace(cls, workspace_name: str, agent_name: str) -> Dict:
        """Get the position of an agent within the workspace hierarchy.
        
        Args:
            workspace_name: Name of the workspace
            agent_name: Name of the agent
            
        Returns:
            Dict with position information
        """
        db = DatabaseManager()
        
        # Get workspace info
        workspace_info = db.get_workspace_info(workspace_name)
        if not workspace_info:
            return {'error': 'Workspace not found'}
        
        # Get all agents in workspace
        agents = db.get_workspace_agents(workspace_info['workspace_id'])
        
        # Find the specific agent
        agent_info = None
        window_alias = None
        for agent in agents:
            if agent['alias'] == agent_name:
                agent_info = agent
                # Get window info
                window_info = db.get_window_by_id(agent['window_id'])
                if window_info:
                    window_alias = window_info['alias']
                break
        
        if not agent_info:
            return {'error': 'Agent not found'}
        
        # Count agents in the same window
        window_agents = [a for a in agents if a['window_id'] == agent_info['window_id']]
        
        # Determine if this is the orchestrator
        is_orchestrator = agent_name == f"{workspace_name}_0"
        
        return {
            'workspace': workspace_name,
            'workspace_id': workspace_info['workspace_id'],
            'window': window_alias,
            'window_id': agent_info['window_id'],
            'agent': agent_name,
            'is_orchestrator': is_orchestrator,
            'agents_in_window': len(window_agents),
            'total_agents_in_workspace': len(agents)
        }