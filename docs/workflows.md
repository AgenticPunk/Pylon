# 工作流指南

本指南介绍如何使用 Pylon 的工作流功能来自动化复杂的多步骤操作。

## 概述

Pylon 工作流允许您：
- 按顺序执行多个命令
- 在步骤之间添加延迟
- 协调多个会话的操作
- 自动化重复性任务
- 创建复杂的开发环境

## 工作流格式

工作流使用 JSON 格式定义，包含一个 `workflow` 数组，每个元素是一个操作步骤。

### 基本结构

```json
{
  "workflow": [
    {
      "action": "操作类型",
      "参数名": "参数值",
      "delay": 延迟秒数
    }
  ]
}
```

### 支持的操作

- `create` - 创建新会话
- `add` - 向窗口添加窗格
- `send-prompt` - 发送文本到会话
- `stop` - 停止运行的命令
- `close` - 关闭会话
- `list` - 列出活动会话

### 延迟控制

每个步骤可以包含 `delay` 字段，指定执行前的等待时间（秒）：

```json
{
  "delay": 2,
  "action": "send-prompt",
  "alias": "agent_0",
  "prompt": "开始分析"
}
```

## 基础示例

### 创建并初始化会话

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "dev_session",
      "panes": 2,
      "layout": "horizontal"
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "dev_session_0",
      "prompt": "write a hello world program in Python"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "dev_session_1",
      "prompt": "write unit tests for the hello world program"
    }
  ]
}
```

### 中断并重新开始

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "long_task",
      "panes": 1
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "long_task_0",
      "prompt": "for i in range(1000): print(i); import time; time.sleep(1)"
    },
    {
      "delay": 5,
      "action": "stop",
      "alias": "long_task_0"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "long_task_0",
      "prompt": "print('Task interrupted and restarted!')"
    }
  ]
}
```

## 高级示例

### 开发团队协作

创建一个完整的开发团队，每个成员有特定任务：

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "team",
      "panes": 4,
      "layout": "grid",
      "pane_aliases": ["architect", "frontend", "backend", "tester"]
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "architect",
      "prompt": "设计一个用户认证系统的架构"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "frontend",
      "prompt": "基于架构设计，创建登录页面的React组件"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "backend",
      "prompt": "实现用户认证的REST API端点"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "tester",
      "prompt": "为认证系统编写端到端测试"
    }
  ]
}
```

### 多阶段部署流程

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "deployment",
      "panes": 3,
      "pane_aliases": ["build", "test", "deploy"]
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "build",
      "prompt": "npm run build"
    },
    {
      "delay": 10,
      "action": "send-prompt",
      "alias": "test",
      "prompt": "npm test"
    },
    {
      "delay": 15,
      "action": "send-prompt",
      "alias": "deploy",
      "prompt": "npm run deploy:staging"
    },
    {
      "delay": 20,
      "action": "send-prompt",
      "alias": "deployment",
      "prompt": "echo 'Deployment completed!'"
    }
  ]
}
```

### 调试工作流

创建调试会话并逐步执行：

```json
{
  "workflow": [
    {
      "action": "create",
      "window_alias": "debug",
      "panes": 2,
      "layout": "vertical"
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "debug_0",
      "prompt": "python -m pdb app.py"
    },
    {
      "delay": 3,
      "action": "send-prompt",
      "alias": "debug_0",
      "prompt": "b 42",
      "no_enter": true
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "debug_0",
      "prompt": ""
    },
    {
      "delay": 2,
      "action": "send-prompt",
      "alias": "debug_0",
      "prompt": "c"
    },
    {
      "delay": 1,
      "action": "send-prompt",
      "alias": "debug_1",
      "prompt": "tail -f debug.log"
    }
  ]
}
```

## 配合高级代理配置

工作流可以与高级代理配置结合使用：

```json
{
  "version": "1.0",
  "action": "create",
  "window_alias": "ai_team",
  "panes": 3,
  "agents": [
    {
      "pane_alias": "code_reviewer",
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "You are a code review expert. Focus on security, performance, and best practices."
        }
      }
    },
    {
      "pane_alias": "architect",
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "You are a software architect. Design scalable and maintainable systems."
        }
      }
    },
    {
      "pane_alias": "tester",
      "type": "claude",
      "config": {
        "command": "claude",
        "flags": {
          "--dangerously-skip-permissions": true,
          "--system-prompt": "You are a QA expert. Write comprehensive test cases and find edge cases."
        }
      }
    }
  ]
}
```

然后创建工作流来协调这些代理：

```json
{
  "workflow": [
    {
      "action": "execute",
      "config": "./ai_team_config.json"
    },
    {
      "delay": 3,
      "action": "send-prompt",
      "alias": "architect",
      "prompt": "Design a microservices architecture for an e-commerce platform"
    },
    {
      "delay": 5,
      "action": "send-prompt",
      "alias": "code_reviewer",
      "prompt": "Review the proposed architecture for potential issues"
    },
    {
      "delay": 5,
      "action": "send-prompt",
      "alias": "tester",
      "prompt": "Create a test plan for the proposed architecture"
    }
  ]
}
```

## 实用技巧

### 1. 使用 Shell 脚本增强工作流

创建一个 Shell 脚本来动态生成工作流：

```bash
#!/bin/bash
# generate_workflow.sh

PROJECT_NAME=$1
TASK_COUNT=$2

cat << EOF
{
  "workflow": [
    {"action": "create", "window_alias": "$PROJECT_NAME", "panes": $TASK_COUNT}
EOF

for i in $(seq 0 $((TASK_COUNT-1))); do
  echo ",    {\"delay\": 2, \"action\": \"send-prompt\", \"alias\": \"${PROJECT_NAME}_$i\", \"prompt\": \"Task $i: Implement feature $i\"}"
done

echo "  ]"
echo "}"
```

使用：
```bash
./generate_workflow.sh myproject 5 | pylon execute -
```

### 2. 错误处理

工作流在遇到错误时会停止执行。利用这一特性进行条件执行：

```json
{
  "workflow": [
    {"action": "create", "window_alias": "test_env", "panes": 1},
    {"delay": 2, "action": "send-prompt", "alias": "test_env_0", "prompt": "npm test"},
    {"delay": 10, "action": "send-prompt", "alias": "test_env_0", "prompt": "echo 'Tests passed!'"},
    {"delay": 1, "action": "create", "window_alias": "deploy_env", "panes": 1},
    {"delay": 2, "action": "send-prompt", "alias": "deploy_env_0", "prompt": "npm run deploy"}
  ]
}
```

### 3. 循环和重复

虽然工作流不直接支持循环，但可以通过重复步骤实现：

```json
{
  "workflow": [
    {"action": "create", "window_alias": "monitor", "panes": 1},
    {"delay": 2, "action": "send-prompt", "alias": "monitor_0", "prompt": "htop"},
    {"delay": 5, "action": "stop", "alias": "monitor_0"},
    {"delay": 1, "action": "send-prompt", "alias": "monitor_0", "prompt": "free -h"},
    {"delay": 2, "action": "send-prompt", "alias": "monitor_0", "prompt": "df -h"},
    {"delay": 2, "action": "send-prompt", "alias": "monitor_0", "prompt": "htop"}
  ]
}
```

### 4. 条件执行

使用多个工作流文件实现条件逻辑：

```bash
# check_and_deploy.sh
if pylon list | jq -e '.data | length == 0' > /dev/null; then
  pylon execute setup_workflow.json
else
  pylon execute update_workflow.json
fi
```

## 最佳实践

1. **合理设置延迟**：确保前一个操作完成后再执行下一个
2. **使用有意义的别名**：便于理解和调试
3. **模块化工作流**：将复杂工作流拆分成多个小文件
4. **版本控制**：将工作流文件纳入版本控制系统
5. **文档化**：为复杂工作流添加注释说明

## 故障排除

### 常见问题

1. **步骤执行太快**
   - 增加 `delay` 值
   - 在关键步骤之间添加额外延迟

2. **找不到会话别名**
   - 确保别名拼写正确
   - 使用 `pylon list` 验证会话存在

3. **工作流中断**
   - 检查每个步骤的输出
   - 验证所有必需参数
   - 确保目标会话处于正确状态

### 调试技巧

1. **逐步执行**：将工作流拆分成单个命令测试
2. **日志记录**：在步骤之间添加 echo 命令
3. **状态检查**：在关键步骤后添加 list 操作

```json
{
  "workflow": [
    {"action": "create", "window_alias": "debug_flow", "panes": 1},
    {"action": "list"},
    {"delay": 2, "action": "send-prompt", "alias": "debug_flow_0", "prompt": "echo 'Step 1 completed'"},
    {"action": "list"}
  ]
}
```

## 示例文件

查看 `examples/` 目录中的完整工作流示例：
- `workflow_example.json` - 基础工作流示例
- `interrupt_workflow.json` - 中断和恢复示例
- `automated_workflow.json` - 复杂自动化示例
- `batch_analysis.json` - 批量分析工作流