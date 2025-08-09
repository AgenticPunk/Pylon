# 别名系统

Pylon 使用简洁的别名系统来管理 iTerm2 会话。本文档详细介绍别名的设计理念和使用方法。

## 别名格式

### 窗口别名

格式：`agent_[数字]`

示例：
- `agent_0` - 第一个创建的窗口
- `agent_1` - 第二个创建的窗口
- `agent_2` - 第三个创建的窗口

### 窗格别名

格式：`agent_[窗口编号]_[窗格索引]`

示例：
- `agent_0_0` - agent_0 窗口的第一个窗格
- `agent_0_1` - agent_0 窗口的第二个窗格
- `agent_1_0` - agent_1 窗口的第一个窗格

## 设计理念

### 1. 简洁性

传统的 iTerm2 会话 ID：
```
w-4F8C9A2E-B3D1-4E5A-9C6B-1A2B3C4D5E6F
s-7B9D2F1A-C4E5-4F6A-8D9E-2B3C4D5E6F7A
```

Pylon 别名：
```
agent_0
agent_0_0
```

### 2. 可读性

别名直观地表达了层级关系：
- 看到 `agent_0_2` 立即知道是 `agent_0` 窗口的第三个窗格
- 编号从 0 开始，符合程序员习惯

### 3. 稳定性

- 别名一旦分配就不会改变
- 即使关闭了 `agent_0`，新创建的窗口会是 `agent_1`
- 保证了脚本和自动化的可靠性

## 别名分配规则

### 窗口编号分配

```python
# 伪代码
def get_next_window_number():
    max_number = query("SELECT MAX(number) FROM windows WHERE alias LIKE 'agent_%'")
    return (max_number + 1) if max_number else 0
```

### 窗格索引分配

窗格索引基于创建顺序：
- 第一个窗格（默认存在）：索引 0
- 后续分割创建的窗格：索引 1, 2, 3...

## 使用场景

### 场景 1：开发环境管理

```bash
# 为前端项目创建环境
pylon create --claude-code --working-dir ~/frontend
# 返回: agent_0

# 为后端项目创建环境
pylon create --claude-code --working-dir ~/backend
# 返回: agent_1

# 关闭前端环境
pylon close agent_0
```

### 场景 2：精确控制窗格

```bash
# 创建 4 窗格布局
pylon create --claude-code --panes 4
# 返回: agent_0, 包含 agent_0_0, agent_0_1, agent_0_2, agent_0_3

# 只关闭第三个窗格
pylon close agent_0_2

# 其他窗格继续运行
```

### 场景 3：脚本自动化

```bash
#!/bin/bash
# 创建测试环境
TEST_ENV=$(pylon create --claude-code --panes 3 | jq -r '.codename')

# 获取所有窗格别名
PANES=$(pylon list | jq -r ".data[] | select(.window_alias == \"$TEST_ENV\") | .panes[].alias")

# 对每个窗格执行操作
for pane in $PANES; do
    echo "处理窗格: $pane"
    # 这里可以添加其他操作
done

# 清理环境
pylon close $TEST_ENV
```

## 别名查询

### 查看所有活动别名

```bash
pylon list
```

### 使用 jq 过滤

```bash
# 只显示窗口别名
pylon list | jq -r '.data[].window_alias'

# 显示特定窗口的窗格
pylon list | jq -r '.data[] | select(.window_alias == "agent_0") | .panes[].alias'

# 统计每个窗口的窗格数
pylon list | jq '.data[] | {window: .window_alias, pane_count: (.panes | length)}'
```

## 别名与数据库

### 数据库存储

别名在 SQLite 数据库中的存储结构：

**windows 表**：
| window_id | alias | created_at | status |
|-----------|-------|------------|--------|
| w-ABC123 | agent_0 | 2024-01-15 10:00:00 | active |
| w-DEF456 | agent_1 | 2024-01-15 11:00:00 | active |

**panes 表**：
| pane_id | window_id | alias | pane_index | status |
|---------|-----------|--------|------------|--------|
| s-GHI789 | w-ABC123 | agent_0_0 | 0 | active |
| s-JKL012 | w-ABC123 | agent_0_1 | 1 | active |

### 查询示例

```sql
-- 查找特定别名的窗格
SELECT * FROM panes WHERE alias = 'agent_0_1';

-- 获取窗口的所有窗格
SELECT * FROM panes WHERE window_id = (
    SELECT window_id FROM windows WHERE alias = 'agent_0'
);

-- 统计活动会话
SELECT COUNT(DISTINCT window_id) as window_count,
       COUNT(*) as total_panes
FROM panes WHERE status = 'active';
```

## 高级用法

### 1. 别名模式匹配

虽然 Pylon 使用固定格式，但您可以在脚本中使用模式匹配：

```bash
# 关闭所有 agent_0 的窗格
pylon list | jq -r '.data[].panes[] | select(.alias | startswith("agent_0_")) | .alias' | xargs -I {} pylon close {}
```

### 2. 别名重命名（未来功能）

计划添加别名重命名功能：
```bash
# 未来版本
pylon rename agent_0 frontend_dev
pylon rename agent_1 backend_api
```

### 3. 别名导出/导入（未来功能）

计划支持会话配置的导出导入：
```bash
# 未来版本
pylon export agent_0 > frontend_session.json
pylon import frontend_session.json --as frontend_dev
```

## 最佳实践

1. **记录关键别名**：在项目文档中记录重要会话的别名
2. **使用环境变量**：在脚本中使用环境变量存储别名
   ```bash
   export FRONTEND_SESSION=agent_0
   export BACKEND_SESSION=agent_1
   ```
3. **定期清理**：定期使用 `pylon list` 检查并清理不活动的会话
4. **避免硬编码**：在脚本中动态获取别名而不是硬编码

## 故障排除

### 别名不存在

错误信息：
```json
{
  "status": "error",
  "message": "No active pane found with alias: agent_0_5"
}
```

解决方法：
1. 使用 `pylon list` 确认别名存在
2. 检查是否已经关闭了该会话

### 别名冲突

Pylon 的设计保证不会出现别名冲突，因为：
- 使用自增编号
- 数据库级别的唯一性约束
- 原子操作保证并发安全

## 总结

Pylon 的别名系统提供了：
- **简单直观**的会话标识
- **层级清晰**的组织结构
- **脚本友好**的接口
- **可靠稳定**的引用方式

通过合理使用别名系统，您可以高效地管理复杂的 iTerm2 会话布局。