# 数据库设计

Pylon 使用 SQLite 数据库来持久化存储会话信息。本文档详细介绍数据库的设计和实现。

## 数据库位置

数据库文件存储在用户主目录下：
```
~/.pylon/sessions.db
```

首次运行时会自动创建目录和数据库文件。

## 数据库架构

### ER 图

```
┌─────────────┐         ┌──────────────┐
│   windows   │ 1     N │    panes     │
├─────────────┤─────────├──────────────┤
│ id (PK)     │         │ id (PK)      │
│ window_id   │         │ pane_id      │
│ alias       │         │ window_id(FK)│
│ created_at  │         │ tab_id       │
│ status      │         │ alias        │
└─────────────┘         │ pane_index   │
                        │ command      │
                        │ pwd          │
                        │ created_at   │
                        │ status       │
                        └──────────────┘
```

## 表结构详解

### windows 表

存储窗口级别的信息。

```sql
CREATE TABLE windows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    window_id TEXT UNIQUE NOT NULL,    -- iTerm2 窗口 ID
    alias TEXT UNIQUE NOT NULL,        -- 窗口别名 (如 agent_0)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'active'       -- 状态: active/closed
);
```

**字段说明**：
- `id`: 自增主键
- `window_id`: iTerm2 分配的唯一窗口标识符
- `alias`: Pylon 分配的简短别名
- `created_at`: 创建时间戳
- `status`: 窗口状态，用于软删除

### panes 表

存储窗格级别的详细信息。

```sql
CREATE TABLE panes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pane_id TEXT UNIQUE NOT NULL,      -- iTerm2 会话 ID
    window_id TEXT NOT NULL,           -- 所属窗口 ID
    tab_id TEXT NOT NULL,              -- 所属标签页 ID
    alias TEXT UNIQUE NOT NULL,        -- 窗格别名 (如 agent_0_0)
    pane_index INTEGER NOT NULL,       -- 窗格索引 (0, 1, 2...)
    command TEXT,                      -- 运行的命令
    pwd TEXT,                          -- 工作目录
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status TEXT DEFAULT 'active',      -- 状态: active/closed
    FOREIGN KEY (window_id) REFERENCES windows(window_id)
);
```

**字段说明**：
- `id`: 自增主键
- `pane_id`: iTerm2 分配的会话 ID
- `window_id`: 关联的窗口 ID
- `tab_id`: iTerm2 标签页 ID
- `alias`: Pylon 分配的窗格别名
- `pane_index`: 窗格在窗口中的索引位置
- `command`: 窗格中运行的命令
- `pwd`: 窗格的工作目录
- `created_at`: 创建时间戳
- `status`: 窗格状态

### 索引

为了优化查询性能，创建了以下索引：

```sql
CREATE INDEX idx_panes_window_id ON panes(window_id);
CREATE INDEX idx_panes_alias ON panes(alias);
```

## 常用查询

### 1. 获取下一个窗口编号

```sql
SELECT MAX(CAST(SUBSTR(alias, 7) AS INTEGER)) 
FROM windows 
WHERE alias LIKE 'agent_%';
```

### 2. 查找活动窗口

```sql
SELECT * FROM windows 
WHERE status = 'active' 
ORDER BY created_at DESC;
```

### 3. 获取窗口的所有窗格

```sql
SELECT * FROM panes 
WHERE window_id = ? AND status = 'active' 
ORDER BY pane_index;
```

### 4. 根据别名查找窗格

```sql
SELECT * FROM panes 
WHERE alias = ? AND status = 'active';
```

### 5. 统计活动会话

```sql
SELECT 
    COUNT(DISTINCT window_id) as active_windows,
    COUNT(*) as total_panes
FROM panes 
WHERE status = 'active';
```

## 数据生命周期

### 创建流程

1. **创建窗口记录**
   ```python
   # 获取下一个可用编号
   window_num = get_next_window_number()
   # 生成别名
   alias = f"agent_{window_num}"
   # 插入记录
   INSERT INTO windows (window_id, alias) VALUES (?, ?)
   ```

2. **创建窗格记录**
   ```python
   for i, pane in enumerate(panes):
       pane_alias = f"{window_alias}_{i}"
       INSERT INTO panes (...) VALUES (...)
   ```

### 关闭流程

使用软删除策略，保留历史记录：

1. **关闭窗格**
   ```sql
   UPDATE panes SET status = 'closed' WHERE alias = ?
   ```

2. **关闭窗口**
   ```sql
   -- 更新窗口状态
   UPDATE windows SET status = 'closed' WHERE window_id = ?
   -- 更新所有子窗格
   UPDATE panes SET status = 'closed' WHERE window_id = ?
   ```

### 同步机制（计划中）

未来版本将实现与 iTerm2 的状态同步：

```python
def sync_with_iterm(active_session_ids):
    # 标记不在活动列表中的会话为已关闭
    UPDATE panes SET status = 'closed' 
    WHERE pane_id NOT IN (active_session_ids) 
    AND status = 'active'
    
    # 更新窗口状态
    UPDATE windows SET status = 'closed' 
    WHERE window_id NOT IN (
        SELECT DISTINCT window_id FROM panes WHERE status = 'active'
    )
```

## 数据完整性

### 约束

1. **唯一性约束**
   - window_id 必须唯一
   - pane_id 必须唯一
   - alias 必须唯一

2. **外键约束**
   - panes.window_id 必须引用有效的 windows.window_id

3. **非空约束**
   - 关键字段不允许为 NULL

### 事务处理

关键操作使用事务保证原子性：

```python
with sqlite3.connect(self.db_path) as conn:
    conn.execute("BEGIN")
    try:
        # 创建窗口
        conn.execute("INSERT INTO windows ...")
        # 创建多个窗格
        for pane in panes:
            conn.execute("INSERT INTO panes ...")
        conn.execute("COMMIT")
    except:
        conn.execute("ROLLBACK")
        raise
```

## 性能优化

### 1. 连接池

虽然 SQLite 是文件数据库，但仍应注意：
- 使用 `with` 语句自动管理连接
- 避免长时间持有连接

### 2. 批量操作

批量插入示例：
```python
conn.executemany(
    "INSERT INTO panes (...) VALUES (...)",
    [(pane1_data), (pane2_data), (pane3_data)]
)
```

### 3. 查询优化

- 使用索引字段进行查询
- 避免 `SELECT *`，只查询需要的字段
- 使用 LIMIT 限制结果集大小

## 维护和备份

### 数据库维护

定期执行 VACUUM 优化数据库：
```bash
sqlite3 ~/.pylon/sessions.db "VACUUM;"
```

### 备份策略

简单备份：
```bash
cp ~/.pylon/sessions.db ~/.pylon/sessions_backup_$(date +%Y%m%d).db
```

### 数据清理

清理旧的已关闭会话：
```sql
-- 删除 30 天前关闭的会话
DELETE FROM panes 
WHERE status = 'closed' 
AND created_at < datetime('now', '-30 days');

-- 清理无窗格的窗口
DELETE FROM windows 
WHERE window_id NOT IN (
    SELECT DISTINCT window_id FROM panes
);
```

## 调试和诊断

### 查看数据库内容

```bash
# 打开数据库
sqlite3 ~/.pylon/sessions.db

# 查看表结构
.schema

# 查看所有活动窗口
SELECT * FROM windows WHERE status = 'active';

# 查看特定窗口的窗格
SELECT * FROM panes WHERE window_id = 'w-ABC123';
```

### 常见问题

1. **数据库锁定**
   - 原因：并发访问冲突
   - 解决：使用 WAL 模式
   ```sql
   PRAGMA journal_mode=WAL;
   ```

2. **数据不一致**
   - 原因：异常终止
   - 解决：启动时执行一致性检查

3. **性能下降**
   - 原因：数据碎片
   - 解决：定期 VACUUM

## 未来扩展

### 计划添加的表

1. **session_configs** - 存储会话配置模板
2. **command_history** - 记录命令执行历史
3. **user_preferences** - 用户偏好设置

### 计划添加的字段

1. **windows 表**
   - `title`: 窗口标题
   - `notes`: 用户备注

2. **panes 表**
   - `exit_code`: 命令退出码
   - `last_active`: 最后活动时间

## 总结

Pylon 的数据库设计遵循了：
- **简单性**：只包含必要的表和字段
- **可扩展性**：易于添加新功能
- **可靠性**：使用事务和约束保证数据完整性
- **性能**：通过索引和优化保证查询效率

这种设计确保了 Pylon 能够可靠地管理会话信息，同时为未来的功能扩展留下了空间。