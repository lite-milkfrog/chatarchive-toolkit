# ChatArchive Toolkit

**让 AI Agent 读懂你的 QQ 与微信聊天记录。**

一套面向 Windows 的本地聊天归档与 Agent 接入工具箱，将 QQ Chat Exporter、NapCat、Weport、WeFlow CLI 和 ChatArchive MCP 整合为一条清晰的配置路径。无论你是想搭建个人知识库、整理群消息、提取待办，还是让自己的 AI 助手接入聊天历史，都可以从这里开始。

[完整安装包](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit-Full.zip) · [轻量工具包](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit.zip) · [Agent 配置指南](AGENTS.md) · [安装说明](OFFLINE.md)

## 能做什么

| 能力 | QQ | 微信 |
| --- | --- | --- |
| 读取最近消息 | QCE / NapCat | WeFlow CLI / Weport MCP |
| 查看会话、联系人与群聊 | ChatArchive MCP | Weport / ChatArchive MCP |
| 查询已归档历史与关键词 | ChatArchive MCP | ChatArchive MCP / Weport 索引 |
| 导出与本地浏览 | QCE / HTML 工作台 | Weport / HTML 工作台 |
| 查看已归档图片与附件 | ChatArchive MCP | ChatArchive MCP |
| 接入支持 MCP 的 AI Agent | HTTP / stdio | HTTP / stdio |

想象一下：你可以让 Agent 汇总指定群聊的新通知、从聊天记录提取任务、查找过去讨论过的问题，或者将值得保留的内容整理到自己的知识库。聊天内容来自你在本机已授权的数据源。

## 快速开始

Windows 10 / 11，PowerShell 5.1+。已有组件可以直接复用；新版 Python MCP 适配器需要 Python 3.10+。

### 方式 A：新电脑，完整安装

1. 下载 [ChatArchive-Toolkit-Full.zip](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit-Full.zip)，在文件页选择下载原文件（328 MB）。
2. 解压到一个独立目录，运行 `Install.cmd`，安装器会校验离线载荷并配置图形工作台。
3. 运行 `Scan.cmd` 和 `Configure.cmd`，生成环境清单与 MCP 配置模板。
4. 通过工作台或 `Start.cmd` 启动所需工具，完成 QQ / 微信账号正常登录与授权。
5. 如需新版实时适配器，运行 `InstallAdapter.cmd`，随后再次运行 `Configure.cmd`。

完整包内置旧版离线底座、QQ 导出工具、Weport、WeFlow CLI、图形工作台及打包 MCP。新版 Python 依赖可按需安装。详细步骤见 [OFFLINE.md](OFFLINE.md)。

### 方式 B：已有 QQ / 微信读取工具，快速接入

下载 [轻量工具包](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit.zip) 或克隆仓库：

```powershell
git clone https://github.com/lite-milkfrog/chatarchive-toolkit.git
cd chatarchive-toolkit
.\Scan.cmd
.\Configure.cmd
.\Doctor.cmd
```

扫描器会识别常见安装目录、运行实例及 MCP 端口，优先复用已有环境。生成的配置模板在 `runtime/mcp-config.example.json`，按客户端格式合并到 WAC、Codex、Claude Desktop 或其他 MCP 客户端，再重新加载工具。

## 直接交给 Agent

复制下面这段话，把本仓库地址一起发给拥有本地终端、文件或桌面操作能力的 Agent。它可以从扫描环境开始，主动完成配置，而不是只给你一份教程。

```text
请接管 ChatArchive Toolkit 的本机部署与验收。

仓库：https://github.com/lite-milkfrog/chatarchive-toolkit
目标：让当前电脑的 AI Agent 具备 QQ、微信实时读取与离线归档查询能力。

1. 阅读 README.md、AGENTS.md、OFFLINE.md 和 UPSTREAM.md。
2. 运行 Scan.cmd，检查已有 QQ / 微信读取组件、安装路径、运行服务、
   MCP 客户端及可复用能力。
3. 优先复用现有环境；缺少组件时从上游获取兼容版本，或使用完整离线包安装。
   需要账号登录或授权时，引导我在本机完成对应操作。
4. 运行 Configure.cmd，按当前 Agent 客户端的实际格式合并所需 MCP
   配置，重新加载并确认 chatarchive / weport 工具可枚举。
5. 检查连接、授权和会话索引。请我指定测试会话，分别验证 QQ、微信
   实时读取与离线查询；可选验证已归档附件。
6. 遇到失败，定位依赖、路径、端口、授权或数据索引问题，修复后复测。
7. 最后汇总已接入工具、可用能力、启动方式、实际验收结果与剩余事项。

以 AGENTS.md 为执行协议，配置过程中保留当前正常运行的环境，
聊天数据及授权凭据留在本机。
```

Agent 的执行路径：**发现环境 → 选择组件 → 安装或复用 → 注册 MCP → 实际读取验证 → 交付启动方式。**

## 工具架构

```mermaid
flowchart TD
    A[AI Agent / MCP Client] --> B[ChatArchive MCP]
    A --> C[Weport MCP]
    B --> D[QQ Chat Exporter + NapCat]
    B --> E[WeFlow CLI]
    B --> F[Local Archives]
    C --> G[Weport]
    D --> H[QQ]
    E --> I[WeChat]
    G --> I
```

| 入口 | 用途 |
| --- | --- |
| `Install.cmd` | 安装完整离线底座，或在轻量包中生成配置 |
| `Scan.cmd` | 发现组件、路径、服务与端口 |
| `Configure.cmd` | 生成 MCP 接入模板 |
| `Start.cmd` | 统一启动菜单，按需打开读取组件 |
| `Doctor.cmd` | 检查运行状态与故障线索 |
| `InstallAdapter.cmd` | 安装新版 Python MCP 适配器 |
| `legacy/` | 原离线工作台、安装脚本及 MCP 源码 |
| `scripts/` | QQ / 微信本地归档索引与浏览器页面生成器 |

## 验收与文档

当前开发环境已验证 QQ 和微信的实时读取、离线读取，以及 Weport MCP、WeFlow CLI；独立空目录安装通过，4 项合成测试通过。不同电脑的客户端版本与首次账号授权仍需本机验收。

- [AGENTS.md](AGENTS.md)：Agent 执行协议、接入和故障排查
- [DOWNLOAD.md](DOWNLOAD.md)：完整包的 Git LFS 下载与 SHA256 校验
- [OFFLINE.md](OFFLINE.md)：完整离线底座安装流程
- [PORTABLE-MCP.md](PORTABLE-MCP.md)：新版适配器配置
- [UPSTREAM.md](UPSTREAM.md)：上游项目、版本与来源
- [FINAL-VALIDATION.md](FINAL-VALIDATION.md)：实际测试与交付记录

## 上游项目

感谢 [QQ Chat Exporter](https://github.com/shuakami/qq-chat-exporter)、[NapCatQQ](https://github.com/NapNeko/NapCatQQ)、[Weport](https://github.com/Panther114/Weport)、[WeFlow](https://github.com/334456777/WeFlow) 和 [NapCatQQ Desktop](https://github.com/NapNeko/NapCatQQ-Desktop) 的开发者。

第三方组件遵循各自许可证，详见 `legacy/licenses/` 与 [UPSTREAM.md](UPSTREAM.md)。包含非商业使用限制的组件按相应条款使用。项目面向个人本机数据管理与 Agent 接入。
