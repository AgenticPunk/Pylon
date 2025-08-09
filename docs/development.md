# 开发指南

本指南帮助开发者理解如何扩展和改进 Pylon。

## 开发环境设置

### 1. 克隆仓库

```bash
git clone <repository-url>
cd iterm-sdk
```

### 2. 创建虚拟环境

```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
```

### 3. 安装开发依赖

```bash
pip install -e ".[dev]"  # 包含开发工具
```

建议添加到 `setup.py`：

```python
extras_require={
    'dev': [
        'pytest>=6.0',
        'pytest-asyncio',
        'black',
        'flake8',
        'mypy',
    ]
}
```

### 4. 配置 pre-commit

创建 `.pre-commit-config.yaml`：

```yaml
repos:
  - repo: https://github.com/psf/black
    rev: 23.1.0
    hooks:
      - id: black
  - repo: https://github.com/PyCQA/flake8
    rev: 6.0.0
    hooks:
      - id: flake8
```

## 项目结构

```
iterm-sdk/
├── pylon/
│   ├── __init__.py
│   ├── cli.py              # CLI 入口
│   ├── commands/           # 命令实现
│   │   ├── __init__.py
│   │   ├── create.py
│   │   ├── close.py
│   │   └── list.py
│   └── utils/              # 工具类
│       ├── __init__.py
│       ├── iterm_manager.py
│       └── db_manager.py
├── docs/                   # 文档
├── tests/                  # 测试
├── setup.py               # 安装配置
├── requirements.txt       # 依赖
└── README.md             # 项目说明
```

## 代码规范

### Python 代码风格

遵循 PEP 8 规范，使用 Black 格式化：

```bash
black pylon/
```

### 命名约定

- **类名**：使用 PascalCase，如 `ITermManager`
- **函数名**：使用 snake_case，如 `create_window`
- **常量**：使用 UPPER_SNAKE_CASE，如 `DEFAULT_LAYOUT`
- **私有方法**：使用前缀下划线，如 `_create_grid_panes`

### 类型注解

使用 Python 类型注解：

```python
from typing import Dict, List, Optional, Any

async def create_session(
    self,
    connection: iterm2.Connection,
    panes: int = 3,
    layout: str = 'horizontal'
) -> Dict[str, Any]:
    """创建会话并返回会话信息"""
    pass
```

### 文档字符串

使用 Google 风格的文档字符串：

```python
def create_window(self, window_id: str) -> str:
    """创建新的窗口记录。
    
    Args:
        window_id: iTerm2 窗口 ID
        
    Returns:
        分配的窗口别名 (如 'agent_0')
        
    Raises:
        DatabaseError: 数据库操作失败时
    """
    pass
```

## 添加新功能

### 示例：添加 Jupyter 会话类型

#### 1. 修改 create 命令

编辑 `pylon/commands/create.py`：

```python
@click.command()
@click.option('--claude-code', is_flag=True, help='Create Claude Code session')
@click.option('--jupyter', is_flag=True, help='Create Jupyter session')  # 新增
# ... 其他选项 ...
def create(claude_code, jupyter, panes, layout, command, fullscreen, working_dir):
    """Create various development sessions with iTerm2."""
    
    # 确定会话类型
    if claude_code:
        session_type = 'claude-code'
        if not command:
            command = 'claude --dangerously-skip-permissions'
    elif jupyter:  # 新增
        session_type = 'jupyter'
        if not command:
            command = 'jupyter lab'
    else:
        click.echo(json.dumps({
            "status": "error",
            "message": "Please specify a session type"
        }))
        sys.exit(1)
    
    # ... 继续现有逻辑 ...
```

#### 2. 扩展 ITermManager

可选：为特殊会话类型添加专门方法：

```python
async def create_jupyter_session(self, connection, **kwargs):
    """创建专门的 Jupyter 会话。
    
    可以包含特殊的设置，如：
    - 自动打开浏览器
    - 设置环境变量
    - 配置端口转发
    """
    # 设置 Jupyter 特定的环境
    kwargs['command'] = kwargs.get('command', 'jupyter lab')
    
    # 调用基础方法
    result = await self.create_claude_session(connection, **kwargs)
    
    # 添加 Jupyter 特定信息
    result['jupyter_url'] = 'http://localhost:8888'
    
    return result
```

#### 3. 更新文档

在 `docs/commands.md` 中添加：

```markdown
#### --jupyter
- **类型**: 标志
- **说明**: 创建 Jupyter Lab 会话
- **默认命令**: jupyter lab
- **示例**: `pylon create --jupyter --panes 2`
```

### 示例：添加配置文件支持

#### 1. 创建配置模块

创建 `pylon/utils/config.py`：

```python
import json
import os
from pathlib import Path
from typing import Dict, Any

class ConfigManager:
    """管理 Pylon 配置文件。"""
    
    def __init__(self):
        self.config_dir = Path.home() / '.pylon'
        self.config_file = self.config_dir / 'config.json'
        self.sessions_dir = self.config_dir / 'sessions'
        self._ensure_dirs()
    
    def _ensure_dirs(self):
        """确保配置目录存在。"""
        self.config_dir.mkdir(exist_ok=True)
        self.sessions_dir.mkdir(exist_ok=True)
    
    def save_session_config(self, name: str, config: Dict[str, Any]):
        """保存会话配置。"""
        config_path = self.sessions_dir / f"{name}.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
    
    def load_session_config(self, name: str) -> Dict[str, Any]:
        """加载会话配置。"""
        config_path = self.sessions_dir / f"{name}.json"
        if not config_path.exists():
            raise ValueError(f"Configuration '{name}' not found")
        
        with open(config_path, 'r') as f:
            return json.load(f)
    
    def list_session_configs(self) -> List[str]:
        """列出所有保存的配置。"""
        configs = []
        for config_file in self.sessions_dir.glob("*.json"):
            configs.append(config_file.stem)
        return sorted(configs)
```

#### 2. 添加 save 命令

创建 `pylon/commands/save.py`：

```python
import click
import json
from pylon.utils.config import ConfigManager

@click.command()
@click.argument('name')
@click.option('--panes', '-p', default=3)
@click.option('--layout', '-l', default='horizontal')
@click.option('--command', '-c')
@click.option('--working-dir', '-d')
def save(name, panes, layout, command, working_dir):
    """保存会话配置以供复用。"""
    config = ConfigManager()
    
    session_config = {
        'panes': panes,
        'layout': layout,
        'command': command,
        'working_dir': working_dir
    }
    
    try:
        config.save_session_config(name, session_config)
        print(json.dumps({
            "status": "success",
            "message": f"Configuration '{name}' saved successfully"
        }))
    except Exception as e:
        print(json.dumps({
            "status": "error",
            "message": str(e)
        }))
```

#### 3. 修改 create 支持加载配置

```python
@click.option('--from-config', help='Load configuration from saved profile')
def create(..., from_config):
    if from_config:
        config_manager = ConfigManager()
        saved_config = config_manager.load_session_config(from_config)
        # 应用保存的配置
        panes = saved_config.get('panes', panes)
        layout = saved_config.get('layout', layout)
        # ...
```

## 测试

### 单元测试

创建 `tests/test_db_manager.py`：

```python
import pytest
import tempfile
from pathlib import Path
from pylon.utils.db_manager import DatabaseManager

@pytest.fixture
def temp_db():
    """创建临时数据库用于测试。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # 临时修改数据库路径
        original_init = DatabaseManager.__init__
        
        def mock_init(self):
            self.db_path = Path(tmpdir) / 'test.db'
            self._init_db()
        
        DatabaseManager.__init__ = mock_init
        yield DatabaseManager()
        DatabaseManager.__init__ = original_init

def test_window_creation(temp_db):
    """测试窗口创建和别名分配。"""
    db = temp_db
    
    # 创建第一个窗口
    alias1 = db.create_window("w-test1")
    assert alias1 == "agent_0"
    
    # 创建第二个窗口
    alias2 = db.create_window("w-test2")
    assert alias2 == "agent_1"
    
    # 验证窗口信息
    window = db.get_window_by_alias("agent_0")
    assert window is not None
    assert window['window_id'] == "w-test1"
    assert window['status'] == 'active'

def test_pane_creation(temp_db):
    """测试窗格创建。"""
    db = temp_db
    
    # 先创建窗口
    window_alias = db.create_window("w-test")
    
    # 创建窗格
    pane_info = {
        'pane_id': 's-test1',
        'window_id': 'w-test',
        'tab_id': 't-test',
        'command': 'test command',
        'pwd': '/test/path'
    }
    
    pane_alias = db.create_pane(pane_info, window_alias, 0)
    assert pane_alias == "agent_0_0"
    
    # 验证窗格信息
    pane = db.get_pane_by_alias(pane_alias)
    assert pane is not None
    assert pane['command'] == 'test command'
```

### 集成测试

创建 `tests/test_integration.py`：

```python
import pytest
import asyncio
from click.testing import CliRunner
from pylon.cli import cli

def test_create_command():
    """测试 create 命令的集成。"""
    runner = CliRunner()
    
    # 注意：这需要 iTerm2 运行和 API 启用
    result = runner.invoke(cli, ['create', '--claude-code', '--panes', '2'])
    
    if result.exit_code == 0:
        # 解析 JSON 输出
        import json
        output = json.loads(result.output.split('\n')[1])  # 第二行是结果
        assert output['status'] == 'success'
        assert 'codename' in output
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_db_manager.py

# 运行带覆盖率的测试
pytest --cov=pylon

# 运行并生成 HTML 报告
pytest --cov=pylon --cov-report=html
```

## 调试技巧

### 1. 启用详细日志

添加日志支持：

```python
import logging

# 在模块顶部
logger = logging.getLogger(__name__)

# 在函数中
logger.debug(f"Creating window with ID: {window_id}")
```

### 2. 交互式调试

使用 iPython 进行交互式调试：

```python
import IPython; IPython.embed()  # 断点
```

### 3. iTerm2 API 调试

```python
# 打印 iTerm2 对象信息
print(f"Window ID: {window.window_id}")
print(f"Tab ID: {tab.tab_id}")
print(f"Session ID: {session.session_id}")
```

## 发布流程

### 1. 更新版本号

编辑 `pylon/__init__.py`：

```python
__version__ = "0.2.0"  # 更新版本
```

### 2. 更新 CHANGELOG

创建 `CHANGELOG.md`：

```markdown
# Changelog

## [0.2.0] - 2024-01-20

### Added
- Jupyter session support
- Configuration file support

### Fixed
- Window closing bug

### Changed
- Improved error messages
```

### 3. 创建发布

```bash
# 创建标签
git tag v0.2.0

# 推送标签
git push origin v0.2.0

# 构建包
python setup.py sdist bdist_wheel

# 上传到 PyPI (需要配置)
twine upload dist/*
```

## 贡献指南

### 提交信息格式

使用约定式提交：

```
feat: 添加 Jupyter 会话支持
fix: 修复窗口关闭时的错误
docs: 更新 API 文档
test: 添加数据库管理器测试
refactor: 重构布局算法
```

### Pull Request 流程

1. Fork 项目
2. 创建功能分支：`git checkout -b feature/jupyter-support`
3. 提交更改：`git commit -m "feat: add jupyter support"`
4. 推送分支：`git push origin feature/jupyter-support`
5. 创建 Pull Request

### 代码审查标准

- [ ] 代码符合项目风格
- [ ] 添加了适当的测试
- [ ] 更新了相关文档
- [ ] 所有测试通过
- [ ] 没有引入新的依赖（或已讨论）

## 常见问题

### Q: 如何测试 iTerm2 相关功能？

A: 可以创建 mock 对象：

```python
from unittest.mock import Mock, AsyncMock

# Mock iTerm2 连接
mock_connection = Mock()
mock_window = AsyncMock()
mock_window.window_id = "w-test"
```

### Q: 如何处理异步代码的测试？

A: 使用 pytest-asyncio：

```python
import pytest

@pytest.mark.asyncio
async def test_async_function():
    result = await some_async_function()
    assert result == expected
```

### Q: 如何添加新的依赖？

A: 更新 `setup.py` 和 `requirements.txt`：

```python
# setup.py
install_requires=[
    "click>=8.0.0",
    "iterm2>=2.7",
    "new-package>=1.0.0",  # 新增
]
```

## 资源链接

- [iTerm2 Python API 文档](https://iterm2.com/python-api/)
- [Click 文档](https://click.palletsprojects.com/)
- [SQLite 文档](https://www.sqlite.org/docs.html)
- [Python asyncio 文档](https://docs.python.org/3/library/asyncio.html)

## 总结

开发 Pylon 时请记住：

1. **保持简单**：功能应该直观易用
2. **保持一致**：遵循现有的代码风格和模式
3. **测试优先**：为新功能编写测试
4. **文档完善**：更新相关文档
5. **用户至上**：考虑用户体验和需求

欢迎贡献代码，让 Pylon 变得更好！