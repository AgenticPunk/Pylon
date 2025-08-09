# API 参考

本文档详细介绍 Pylon 的内部 API，供开发者扩展和集成使用。

## 核心类

### ITermManager

负责与 iTerm2 交互的核心管理器。

```python
from pylon.utils.iterm_manager import ITermManager
```

#### 方法

##### create_claude_session()

创建新的 Claude 会话。

```python
async def create_claude_session(
    self,
    connection,
    panes: int = 3,
    layout: str = 'horizontal',
    command: str = 'claude --dangerously-skip-permissions',
    fullscreen: bool = True,
    working_dir: Optional[str] = None,
    window_alias: Optional[str] = None,
    pane_aliases: Optional[List[str]] = None,
    prompt_text: Optional[str] = None
) -> Dict[str, Any]
```

**参数**：
- `connection`: iTerm2 连接对象
- `panes`: 要创建的窗格数量
- `layout`: 布局方式 ('horizontal', 'vertical', 'grid')
- `command`: 在每个窗格中运行的命令
- `fullscreen`: 是否全屏
- `working_dir`: 工作目录路径
- `window_alias`: 自定义窗口别名
- `pane_aliases`: 自定义窗格别名列表
- `prompt_text`: 创建后发送到所有窗格的初始提示文本

**返回值**：
```python
{
    "window_id": "w-ABC123",
    "tab_id": "t-DEF456",
    "panes": [
        {
            "pane_id": "s-GHI789",
            "window_id": "w-ABC123",
            "tab_id": "t-DEF456",
            "index": 0,
            "command": "claude --dangerously-skip-permissions",
            "pwd": "/Users/username/projects"
        }
    ]
}
```

**示例**：
```python
manager = ITermManager()
result = await manager.create_claude_session(
    connection,
    panes=4,
    layout='grid',
    working_dir='/Users/me/project'
)
```

##### add_pane_to_window()

向现有窗口添加新窗格。

```python
async def add_pane_to_window(
    self,
    connection,
    window_id: str,
    command: str = 'claude --dangerously-skip-permissions',
    working_dir: Optional[str] = None,
    prompt_text: Optional[str] = None
) -> Dict[str, Any]
```

**参数**：
- `connection`: iTerm2 连接对象
- `window_id`: 目标窗口 ID
- `command`: 在新窗格中运行的命令
- `working_dir`: 工作目录路径
- `prompt_text`: 创建后发送的初始提示文本

**返回值**：新窗格的信息字典

##### send_prompt_to_panes()

向指定窗格发送提示文本。

```python
async def send_prompt_to_panes(
    self,
    connection,
    pane_ids: List[str],
    prompt_text: str
) -> None
```

**参数**：
- `connection`: iTerm2 连接对象
- `pane_ids`: 目标窗格 ID 列表
- `prompt_text`: 要发送的提示文本

**注意**：此方法会在发送文本前等待 1 秒，确保会话已启动。

##### close_pane()

关闭指定的窗格。

```python
async def close_pane(
    self,
    connection,
    pane_id: str
) -> Dict[str, str]
```

**参数**：
- `connection`: iTerm2 连接对象
- `pane_id`: iTerm2 会话 ID

**返回值**：
```python
{
    "status": "closed",
    "pane_id": "s-ABC123"
}
```

**异常**：
- `ValueError`: 找不到指定的窗格

### DatabaseManager

管理 SQLite 数据库操作。

```python
from pylon.utils.db_manager import DatabaseManager
```

#### 属性

- `db_path`: 数据库文件路径 (Path 对象)

#### 方法

##### get_next_window_number()

获取下一个可用的窗口编号。

```python
def get_next_window_number(self) -> int
```

**返回值**：下一个可用的窗口编号 (从 0 开始)

**示例**：
```python
db = DatabaseManager()
next_num = db.get_next_window_number()  # 返回 0, 1, 2...
```

##### create_window()

创建新的窗口记录。

```python
def create_window(self, window_id: str, custom_alias: Optional[str] = None) -> str
```

**参数**：
- `window_id`: iTerm2 窗口 ID
- `custom_alias`: 自定义窗口别名（可选）

**返回值**：分配的窗口别名 (如 "agent_0" 或自定义别名)

##### create_pane()

创建新的窗格记录。

```python
def create_pane(
    self,
    pane_info: Dict[str, Any],
    window_alias: str,
    pane_index: int,
    custom_alias: Optional[str] = None
) -> str
```

**参数**：
- `pane_info`: 包含窗格信息的字典
  ```python
  {
      "pane_id": "s-ABC123",
      "window_id": "w-DEF456",
      "tab_id": "t-GHI789",
      "command": "claude --dangerously-skip-permissions",
      "pwd": "/Users/username"
  }
  ```
- `window_alias`: 窗口别名
- `pane_index`: 窗格索引
- `custom_alias`: 自定义窗格别名（可选）

**返回值**：分配的窗格别名 (如 "agent_0_0" 或自定义别名)

##### get_pane_by_alias()

根据别名获取窗格信息。

```python
def get_pane_by_alias(self, alias: str) -> Optional[Dict[str, Any]]
```

**参数**：
- `alias`: 窗格别名

**返回值**：窗格信息字典或 None

##### get_window_by_alias()

根据别名获取窗口信息。

```python
def get_window_by_alias(self, alias: str) -> Optional[Dict[str, Any]]
```

##### mark_pane_closed()

标记窗格为已关闭。

```python
def mark_pane_closed(self, alias: str) -> None
```

##### mark_window_closed()

标记窗口及其所有窗格为已关闭。

```python
def mark_window_closed(self, window_id: str) -> None
```

##### get_active_sessions()

获取所有活动会话。

```python
def get_active_sessions(self) -> List[Dict[str, Any]]
```

**返回值**：
```python
[
    {
        "id": 1,
        "window_id": "w-ABC123",
        "alias": "agent_0",
        "created_at": "2024-01-15 10:00:00",
        "status": "active",
        "panes": [
            {
                "id": 1,
                "pane_id": "s-DEF456",
                "alias": "agent_0_0",
                "command": "claude --dangerously-skip-permissions",
                "pwd": "/Users/username"
            }
        ]
    }
]
```

##### sync_with_iterm()

与 iTerm2 同步会话状态。

```python
def sync_with_iterm(self, active_session_ids: List[str]) -> None
```

**参数**：
- `active_session_ids`: 当前活动的 iTerm2 会话 ID 列表

## 命令函数

### create 命令

```python
async def create_session(
    connection,
    session_type: str,
    panes: int,
    layout: str,
    command: str,
    fullscreen: bool,
    working_dir: Optional[str],
    window_alias: Optional[str] = None,
    pane_aliases: Optional[List[str]] = None,
    prompt_text: Optional[str] = None
) -> Dict[str, Any]
```

创建会话的核心异步函数。

### add 命令

```python
async def add_pane(
    connection,
    window_alias: str,
    session_type: str,
    command: str,
    working_dir: Optional[str],
    prompt_text: Optional[str] = None
) -> Dict[str, Any]
```

向现有窗口添加新窗格。

### send-prompt 命令

```python
async def send_prompt_to_session(
    connection,
    alias: str,
    prompt_text: str,
    no_enter: bool = False
) -> Dict[str, Any]
```

向指定会话发送文本提示。如果 `no_enter` 为 False，会自动添加回车键触发执行。

### stop 命令

```python
async def stop_session(
    connection,
    alias: str,
    all_panes: bool = False
) -> Dict[str, Any]
```

向会话发送 ESC 键以停止运行的命令。

### close 命令

```python
async def close_by_alias(
    connection,
    alias: str
) -> Dict[str, Any]
```

根据别名关闭窗口或窗格。

## 使用 iTerm2 API

### 建立连接

```python
import iterm2

async def main(connection):
    # 获取应用实例
    app = await iterm2.async_get_app(connection)
    
    # 创建新窗口
    window = await iterm2.Window.async_create(connection)
    
    # 获取当前标签页
    tab = window.current_tab
    
    # 获取当前会话
    session = tab.current_session

# 运行异步函数
iterm2.run_until_complete(main)
```

### 窗口操作

```python
# 设置全屏
await window.async_set_fullscreen(True)

# 设置窗口大小和位置
frame = iterm2.Frame(
    origin=iterm2.Point(x=100, y=100),
    size=iterm2.Size(width=1400, height=900)
)
await window.async_set_frame(frame)
```

### 会话操作

```python
# 分割窗格
new_session = await session.async_split_pane(vertical=True)

# 发送文本
await session.async_send_text("ls -la\n")

# 发送带回车的文本（执行命令）
await session.async_send_text("python script.py\r")

# 发送 ESC 键（停止运行）
await session.async_send_text("\x1b")

# 关闭会话
await session.async_close()
```

## 扩展 Pylon

### 添加新的会话类型

1. 修改 `create.py` 添加新标志：

```python
@click.option('--jupyter', is_flag=True, help='Create Jupyter session')
def create(claude_code, jupyter, ...):
    if jupyter:
        command = 'jupyter notebook'
        session_type = 'jupyter'
```

2. 在 `ITermManager` 中添加专门的方法：

```python
async def create_jupyter_session(self, connection, **kwargs):
    # 实现 Jupyter 特定的逻辑
    pass
```

### 添加新的布局算法

在 `ITermManager` 中添加新方法：

```python
async def _create_custom_layout(self, base_session, count, sessions_list):
    # 实现自定义布局
    # 例如：2x2 固定网格
    for i in range(2):  # 2 行
        if i > 0:
            row_session = await base_session.async_split_pane(vertical=False)
            sessions_list.append(row_session)
        
        for j in range(1):  # 每行 2 列
            col_session = await sessions_list[-1].async_split_pane(vertical=True)
            sessions_list.append(col_session)
```

### 创建自定义命令

1. 创建新文件 `pylon/commands/custom.py`：

```python
import click
import json

@click.command()
@click.option('--option1', help='Custom option')
def custom(option1):
    """自定义命令描述"""
    print(json.dumps({
        "status": "success",
        "message": f"Custom command executed with {option1}"
    }))
```

2. 在 `cli.py` 中注册：

```python
from pylon.commands import create, close, list, custom

cli.add_command(custom.custom)
```

## 错误处理

### 自定义异常

创建自定义异常类：

```python
class PylonError(Exception):
    """Pylon 基础异常"""
    pass

class SessionNotFoundError(PylonError):
    """会话未找到异常"""
    pass

class DatabaseError(PylonError):
    """数据库操作异常"""
    pass
```

### 统一错误响应

```python
def error_response(message: str, exit_code: int = 1):
    """生成统一的错误响应"""
    print(json.dumps({
        "status": "error",
        "message": message
    }))
    sys.exit(exit_code)
```

## 测试

### 单元测试示例

```python
import pytest
from pylon.utils.db_manager import DatabaseManager

def test_window_alias_generation():
    db = DatabaseManager()
    
    # 第一个窗口应该是 agent_0
    alias1 = db.create_window("w-test1")
    assert alias1 == "agent_0"
    
    # 第二个窗口应该是 agent_1
    alias2 = db.create_window("w-test2")
    assert alias2 == "agent_1"
```

### 集成测试示例

```python
import asyncio
import iterm2
from pylon.utils.iterm_manager import ITermManager

async def test_create_session():
    async with iterm2.Connection() as connection:
        manager = ITermManager()
        result = await manager.create_claude_session(
            connection,
            panes=2,
            layout='horizontal'
        )
        
        assert 'window_id' in result
        assert len(result['panes']) == 2
```

## 最佳实践

1. **异步编程**：始终使用 async/await 处理 iTerm2 操作
2. **错误处理**：捕获并转换所有异常为 JSON 响应
3. **资源管理**：使用上下文管理器处理数据库连接
4. **类型提示**：使用 Python 类型提示提高代码可读性
5. **文档字符串**：为所有公共方法添加详细的文档字符串

## 总结

Pylon 的 API 设计遵循了：
- **模块化**：清晰的层次结构
- **可扩展**：易于添加新功能
- **一致性**：统一的接口和响应格式
- **健壮性**：完善的错误处理

通过理解这些 API，您可以轻松地扩展 Pylon 或将其集成到其他系统中。