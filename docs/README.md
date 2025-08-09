# Pylon 文档

欢迎使用 Pylon - 一个模块化的 iTerm2 会话管理 CLI 工具。

## 文档目录

1. [快速开始](./quick-start.md) - 安装和基本使用
2. [架构设计](./architecture.md) - 系统架构和设计理念
3. [命令参考](./commands.md) - 所有命令的详细说明
4. [别名系统](./alias-system.md) - 理解 Pylon 的别名机制
5. [数据库设计](./database.md) - SQLite 数据库结构
6. [API 参考](./api-reference.md) - 内部 API 文档
7. [开发指南](./development.md) - 扩展和开发新功能

## 项目概述

Pylon 是一个专为 macOS 用户设计的命令行工具，用于管理 iTerm2 终端会话。它的主要特点包括：

- **智能会话管理**：使用简单的别名系统管理复杂的终端布局
- **持久化存储**：使用 SQLite 数据库跟踪所有会话状态
- **JSON 输出**：所有命令返回结构化的 JSON 数据，便于集成
- **模块化设计**：易于扩展新的会话类型和功能

## 核心概念

### 会话（Session）
在 Pylon 中，一个会话代表一个 iTerm2 窗口及其包含的所有窗格（panes）。

### 别名（Alias）
每个窗口和窗格都有一个唯一的别名：
- 窗口别名：`agent_0`、`agent_1` 等
- 窗格别名：`agent_0_0`、`agent_0_1` 等

### 窗格布局（Layout）
支持三种布局方式：
- `horizontal`：水平排列（默认）
- `vertical`：垂直排列
- `grid`：网格布局

## 使用场景

Pylon 特别适合以下场景：

1. **AI 开发**：快速创建多个 Claude 会话进行并行开发
2. **项目管理**：为不同项目创建独立的工作环境
3. **自动化工作流**：通过 JSON API 集成到自动化脚本中
4. **团队协作**：标准化的会话管理便于团队共享配置

## 技术栈

- **Python 3.8+**：主要开发语言
- **Click**：命令行界面框架
- **iTerm2 Python API**：与 iTerm2 交互
- **SQLite**：本地数据存储
- **asyncio**：异步编程支持