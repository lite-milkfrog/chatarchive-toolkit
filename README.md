# ChatArchive Toolkit

面向 Windows 本机、已授权 QQ / 微信账号的 Agent-first 工具箱。新旧读取方式并存；优先复用已正常运行的工具，不覆盖原环境。

## 把这个 README 交给 Agent

> 请完整阅读本仓库 README 和 AGENTS.md。先运行 Scan.cmd（或执行 PowerShell 脚本 -Action Scan），仅盘点安装路径、版本、运行端口、MCP 能力；不要读取或上传聊天正文、账号、密钥。根据实际发现选择复用或从官方上游安装，执行 Configure.cmd 生成本地接入模板，按 AGENTS.md 验收。已有正常服务不得重启。没有用户授权就不要开启读取，不自动登录，不修改原客户端、清理归档或绕过授权。最后报告实际可用的 QQ / 微信实时、离线、媒体、MCP 能力与缺口。

## 使用

Windows 10/11。PowerShell 5.1+。复用现有安装不需要另外装 Python；可移植 MCP 需要 Python 3.10+。
1. 双击 Scan.cmd：扫描常见应用目录和已安装组件，只读。
2. 双击 Configure.cmd：将已发现的路径和非敏感 MCP 模板写入 runtime（本地、不纳入 Git），不会改 WAC/Codex/Claude 原配置。
3. 双击 Start.cmd：选择已有 ChatArchive MCP、QQ QCE、Weport、WeFlow CLI、微信/QQ 离线归档或旧版统一工作台。只有选择具体入口才启动；已在线服务不重启。
4. 双击 Doctor.cmd：复查组件、监听端口、依赖。端口在线不代表真实可读；按 AGENTS.md 进行有界验收。
5. 新电脑缺组件：按 UPSTREAM.md 从官方项目安装，完成正常本机授权后重新扫描；如缺 ChatArchive 自研适配器，运行 InstallAdapter.cmd 建立独立 venv，再在 Start 菜单选择 Portable MCP。不要把当前机器账号或授权文件移植过去。

也可使用命令：
    powershell -NoProfile -File .\ChatArchive-Toolkit.ps1 -Action Scan
    powershell -NoProfile -File .\ChatArchive-Toolkit.ps1 -Action Configure -Root "E:\Apps\ChatArchive"
    powershell -NoProfile -File .\ChatArchive-Toolkit.ps1 -Action Doctor

## 能力清单

| 功能 | 提供者 | 用途 |
|---|---|---|
| QQ 最近消息 | NewNapCat + QQ Chat Exporter (QCE) + ChatArchive MCP | 指定会话的实时本机消息 |
| QQ 导出 | QCE 图形页 | 用户选择会话、时间、导出 JSON |
| QQ 离线查询 | ChatArchive 离线 HTML / MCP | 已导出的历史、搜索、附件 |
| 微信实时读取 | WeFlow CLI + ChatArchive MCP | 指定已授权 profile / 会话 |
| 微信 GUI、导出 | Weport | 已授权本机数据查看、导出 |
| 微信原生 MCP | Weport MCP | 会话、消息、搜索、群聊和统计；索引可能陈旧 |
| 微信离线查询 | ChatArchive 离线 HTML / MCP | 已导出历史、图片、语音、视频（覆盖不保证） |
| 旧统一管理台 | ChatArchive Offline v1.4.0 | 本地工作台、导入、索引、Agent 配置 |
| 远程 Agent | WAC / 本机支持 MCP 的客户端 | 经用户授权的 MCP 转发；不将端口直接暴露公网 |

原生 MCP 默认本机端口：ChatArchive 8988，QCE 40653，Weport 5032（以应用实际设置为准），WAC 9330，旧工作台 43872。具体来源与回退规则见 AGENTS.md。

## 打包边界

本仓库包含启动、扫描、配置、验收、可移植 ChatArchive MCP 源码、依赖清单和第三方来源/许可证。第三方大型安装器保留在单独 Full 发行包的原始离线底座中；不在 Git 源码树重复发布。原 v1.4.0 离线 ZIP 仍保留在原位置，并进入单独的 Full 发行包；源码 ZIP 不包含该大载荷。原始聊天数据库、聊天导出、令牌、密钥、登录态、个人账号 ID 和机器专属配置一律不进入 Git。现有安装不做删除、覆盖或升级。

本次实测范围：当前 Windows 环境扫描、配置生成、端口诊断、源码编译；已在独立空目录验证旧离线底座安装、打包 MCP 检查和合成归档读取；新机的首次账号授权与真实消息验收仍需用户完成。

补充：NapCatQQ Desktop 是另一套独立安装/运行实例；扫描同时列出它与 NewNapCat/QCE。Weport 也可能存在多个安装位置，扫描优先当前运行实例（显式 -WeportRoot 优先），并保留其他已发现路径。不要任意退出、合并或重复启动不同 QQ 实例。Doctor 如果报告 0.0.0.0 监听，需核查本机防火墙和访问控制；不得直接开放公网。

## 完整离线发行包
本版另提供 ChatArchive-Toolkit-Full.zip，内置原始 v1.4.0 离线底座；解压后 Install.cmd 可完成校验和独立安装。详见 OFFLINE.md。源码 ZIP 不含大体积载荷。已安装旧版或当前原生服务不应覆盖。新版 MCP 的 stdio 模板可与旧版并存；Python 依赖安装可能需联网，首次账号正常授权由用户完成。

## 下载完整离线包
完整安装包以 Git LFS 文件保存，下载与 SHA256 验证步骤见 [DOWNLOAD.md](DOWNLOAD.md)。源码 ZIP 仍可直接下载。
