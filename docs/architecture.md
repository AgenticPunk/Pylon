# 架构设计

本文档详细介绍 Pylon 的系统架构和设计理念。

## 系统架构图

```
┌─────────────────┐
│   CLI (Click)   │  ← 用户交互层
├─────────────────┤
│    Commands     │  ← 命令层
├─────────────────┤
│     Utils       │  ← 工具层
├─────────────────┤
│  iTerm2 API     │  ← 终端接口层
├─────────────────┤
│    SQLite DB    │  ← 数据持久层
└─────────────────┘
```

## 核心组件

### 1. CLI 层 (pylon/cli.py)

**职责**：
- 定义命令行接口
- 注册所有可用命令
- 处理版本信息

**设计决策**：
- 使用 Click 框架提供优雅的命令行体验
- 采用命令组模式支持多个子命令
- 所有输出使用 JSON 格式便于程序化处理

### 2. 命令层 (pylon/commands/)

包含三个核心命令：

#### create.py
- **功能**：创建新的 iTerm2 会话
- **设计**：使用标志（flags）来支持不同类型的会话
- **扩展性**：易于添加新的会话类型

#### close.py
- **功能**：关闭窗口或窗格
- **智能识别**：根据别名格式自动判断是窗口还是窗格
- **批量操作**：关闭窗口时自动关闭所有子窗格

#### list.py
- **功能**：列出所有活动会话
- **数据展示**：结构化展示窗口和窗格信息
- **未来规划**：支持与 iTerm2 实时同步

### 3. 工具层 (pylon/utils/)

#### iterm_manager.py
**核心类**：`ITermManager`

**主要方法**：
- `create_claude_session()`: 创建会话的核心逻辑
- `_create_horizontal_panes()`: 水平布局算法
- `_create_vertical_panes()`: 垂直布局算法
- `_create_grid_panes()`: 网格布局算法
- `close_pane()`: 关闭窗格逻辑

**布局算法详解**：

1. **水平布局**：
   ```
   ┌───┬───┬───┐
   │ 1 │ 2 │ 3 │
   └───┴───┴───┘
   ```
   - 从左到右依次分割
   - 每个窗格宽度相等

2. **垂直布局**：
   ```
   ┌───┐
   │ 1 │
   ├───┤
   │ 2 │
   ├───┤
   │ 3 │
   └───┘
   ```
   - 从上到下依次分割
   - 每个窗格高度相等

3. **网格布局**：
   ```
   ┌───┬───┐
   │ 1 │ 2 │
   ├───┼───┤
   │ 3 │ 4 │
   └───┴───┘
   ```
   - 计算最优行列数
   - 先创建行，再分割列

#### db_manager.py
**核心类**：`DatabaseManager`

**设计理念**：
- 单一职责：只负责数据持久化
- 原子操作：确保数据一致性
- 高效查询：使用索引优化性能

**关键方法**：
- `get_next_window_number()`: 自动生成递增的窗口编号
- `create_window()`: 创建窗口记录
- `create_pane()`: 创建窗格记录
- `sync_with_iterm()`: 同步实际状态（待实现）

## 数据流

### 创建会话流程

```
用户输入命令
    ↓
Click 解析参数
    ↓
create.py 验证参数
    ↓
ITermManager 创建 iTerm2 会话
    ↓
DatabaseManager 保存会话信息
    ↓
返回 JSON 结果给用户
```

### 关闭会话流程

```
用户输入别名
    ↓
close.py 解析别名类型
    ↓
DatabaseManager 查询会话信息
    ↓
ITermManager 执行关闭操作
    ↓
DatabaseManager 更新状态
    ↓
返回 JSON 结果给用户
```

## 异步设计

Pylon 使用 Python 的 asyncio 进行异步操作：

```python
# 异步函数示例
async def create_claude_session(self, connection, ...):
    app = await iterm2.async_get_app(connection)
    window = await iterm2.Window.async_create(connection)
    # ...
```

**优势**：
- 非阻塞 I/O 操作
- 更好的性能表现
- 与 iTerm2 API 的原生集成

## 错误处理

### 分层错误处理

1. **命令层**：捕获所有异常，转换为 JSON 错误消息
2. **工具层**：抛出具体的异常类型
3. **数据层**：处理数据库相关错误

### 错误类型

- `ValueError`: 参数验证失败
- `ConnectionError`: iTerm2 连接问题
- `DatabaseError`: 数据库操作失败

## 扩展性设计

### 添加新的会话类型

1. 在 `create.py` 中添加新的标志
2. 实现相应的创建逻辑
3. 更新文档

示例：
```python
@click.option('--jupyter', is_flag=True, help='Create Jupyter session')
```

### 添加新命令

1. 在 `commands/` 目录创建新文件
2. 实现命令逻辑
3. 在 `cli.py` 中注册命令

### 自定义布局

扩展 `ITermManager` 类添加新的布局算法：

```python
async def _create_custom_layout(self, base_session, count, sessions_list):
    # 实现自定义布局逻辑
    pass
```

## 性能考虑

1. **数据库索引**：在别名和 ID 字段上创建索引
2. **批量操作**：关闭窗口时批量处理窗格
3. **连接复用**：重用 iTerm2 连接
4. **懒加载**：只在需要时查询数据

## 安全性

1. **SQL 注入防护**：使用参数化查询
2. **路径验证**：验证工作目录的有效性
3. **命令注入防护**：不直接执行用户输入的命令

## 未来规划

1. **实时同步**：定期同步 iTerm2 实际状态
2. **配置文件**：支持保存和加载会话配置
3. **插件系统**：允许第三方扩展
4. **远程支持**：通过 SSH 管理远程会话