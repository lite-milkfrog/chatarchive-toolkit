# ChatArchive Offline

QQ / 微信聊天记录导出 + 本机 Agent MCP。**一个 ZIP，安装时无需访问 GitHub**。

**v1.4.0：** 统一工作台支持纯黑/纯白主题切换、QQ 状态检测和一键生成 Agent 接入提示词。桌面 ChatArchive 快捷方式会打开 `http://127.0.0.1:43872/`。

## 1. 环境要求

| 组件 | 要求 |
| --- | --- |
| 系统 | Windows 10/11 x64 |
| QQ | Windows NT QQ，构建号 **40768 或更新** |
| 微信 | Windows 微信 **4.x** |
| Python/GitHub | **不需要**，MCP 运行时和导出程序已内置 |
| 客户端 | QQ 或微信装其中一个即可 |

发行包含 QCE 6.4.3、NapCat 4.18.42、Weport 1.3.0、WeFlow CLI 5.0.1。

## 2. 安装：四步

1. 解压 ZIP，运行 **Install-ChatArchive.cmd**。
2. 桌面出现 **ChatArchive** 快捷方式。双击自动启动本地 MCP 和黑色 Web 管理台。
3. 在管理台选择 **导出 QQ** 或 **导出微信**，完成首次本机连接。
4. 点击 **Agent 接入 → 生成接入提示词 → 复制提示词**，发送给本机 Agent。

默认位置：有 D 盘为 D:\Apps\ChatArchiveOffline，否则为 %LOCALAPPDATA%\Programs\ChatArchiveOffline。目标目录已有内容时会停止，不覆盖既有数据。

## 3. QQ 怎么使用

管理台 → **导出 QQ**：

1. **刷新状态**：检测 QCE 是否运行；不会打开其他页面。
2. **配置 QQ 桥接**：首次使用时解压内置 Framework。按提示正常退出 QQ，再通过 napiLoader.bat 启动并登录。
3. **打开 QCE**：浏览器进入 http://127.0.0.1:40653/qce，选择聊天、时间范围并导出 JSON。
4. **同步索引**：更新群聊目录；**导入 QCE JSON**：把导出的历史记录加入本机归档。

已有 QCE 可以直接打开。内置 Standalone 包、Framework 包和 QCE 安装器。

## 4. 微信怎么使用

管理台 → **导出微信**：

1. 打开 **Weport** 图形工具，或 **WeFlow CLI**。
2. 按工具向导完成本机授权，导出 JSON。
3. 点击「导入聊天 JSON」，选择文件夹，导入后 Agent 可检索历史消息。

微信当前支持历史归档查询。

## 5. Agent 接入

管理台 **Agent 接入 → 生成接入提示词**，会生成：

- agent/chatarchive.stdio.json：推荐用于支持本地 stdio MCP 的 Agent；
- agent/chatarchive.http.json：本机 HTTP MCP，地址 http://127.0.0.1:8988/mcp。
- agent/ChatArchive-Agent-Prompt.generated.md：包含本机实际路径、配置、工具验收步骤的完整提示词。

点击 **复制提示词**，直接交给支持本机工具/MCP 的 Agent；也可从 agent 文件夹读取上述三个文件。支持列会话、读取消息、搜索和附件查询。详细操作协议见 AGENTS.md。

## 6. 常见问题

| 需要做什么 | 操作 |
| --- | --- |
| 打开统一管理台 | 桌面 ChatArchive |
| QQ 连接检测 | 导出 QQ → 刷新状态 |
| QQ 导出网页 | 导出 QQ → 打开 QCE |
| QCE 无法访问 | 导出 QQ → 配置 QQ 桥接；检查端口 40653 |
| Agent 找不到 QQ 群 | 导出 QQ → 同步群聊索引 |
| 微信消息搜索不到 | 先从 Weport/WeFlow 导出，再导入 JSON |
| Agent 看不到 MCP 工具 | 将生成的接入提示词交给 Agent，重新加载 MCP |
| 明暗切换 | 右上角“浅色／深色”，自动记住选择 |
| 查看状态 | 概览 → 刷新状态 |

ZIP 内置全部必要程序，不包含私人聊天或登录数据。第三方许可证见 licenses。
