# ChatArchive — Agent Setup Protocol

任务：在仅有 QQ、仅有微信或两者都有的 Windows x64 设备上，把本地聊天数据接入 Agent。优先复用已有登录状态及配置。

## 1. 检查环境

1. 先读 README.md。
2. 如已生成 `agent/ChatArchive-Agent-Prompt.generated.md`，优先使用该提示词中的实际安装路径和 MCP 配置。
2. 新版可通过 `http://127.0.0.1:43872/` 操作统一黑色工作台，全部控制请求仅限本机回环、明确按钮点击和临时会话凭证；不要把 43872 或 8988 暴露到局域网/公网。
2. 安装目录从桌面 ChatArchive 快捷方式定位；默认 D:\Apps\ChatArchiveOffline，或 %LOCALAPPDATA%\Programs\ChatArchiveOffline。
3. 运行 bin\ChatArchive-MCP.exe --check，获取机器可读状态 JSON。
4. 检查 QQ NT 构建号是否不低于 40768，微信是否为 Windows 4.x。不要自动替换或降级用户现有客户端。
5. 检查本机 127.0.0.1:40653（QCE）及 127.0.0.1:8988（MCP）；端口开放不等于已获得会话读取授权。

## 2. QQ

- 如果 QCE 已连接，直接复用，然后运行 bin\ChatArchive-MCP.exe --sync-qq。
- 如果未连接，使用管理台「配置 QQ 桥接」解压本地 Framework 发行包。请用户先正常退出 QQ，然后执行桥接包内 napiLoader.bat 并登录；不要擅自结束现有 QQ 进程。
- QCE 网页：http://127.0.0.1:40653/qce；导出范围由用户授权。
- 对已有 QCE JSON 导出，运行 bin\ChatArchive-MCP.exe --import-qq "导出文件夹"；会保存原生 JSON 及便于检索的结构化副本，不覆盖已有会话归档。
- 若 Framework 适配失败，可检查本包内的 Standalone 与 QCE 安装器；不保证任意新 QQ 版本都直接兼容。

## 3. 微信

- 图形工具：vendor\wechat\Weport\Weport.exe。
- 命令行工具：vendor\wechat\WeFlowCLI\weflow.exe。
- 首次授权读取微信本地数据库由用户在原工具内完成。不得收集或回传密钥。
- 导出 JSON 后运行 bin\ChatArchive-MCP.exe --import-wechat "导出文件夹"。
- 保留历史归档；导入程序不会覆盖已经存在的会话文件。
- 微信本版只确认离线归档读取，不得说已经可以实时监听。

## 4. MCP 连接

管理台会生成 agent\chatarchive.stdio.json 和 agent\chatarchive.http.json。
将 stdio 配置导入支持 MCP 的 Agent，或者使用 HTTP MCP 地址：http://127.0.0.1:8988/mcp。

可验收的工具：

- archive_status：会话统计；
- list_conversations：列出 QQ/微信群；
- read_messages：指定 QQ 群（qq_live=true）或已归档微信会话；
- search_messages：搜索已有归档；
- list_attachments / attachment_info / view_image：附件与图片。

## 5. 最终验收

1. archive_status 显示实际索引数量；
2. list_conversations(platform="qq",category="groups",limit=10) 返回 QQ 群索引；
3. QQ 已授权时，读取用户指定群的 2 条真实消息，确认 source=qq_live_read_only；
4. 微信已导入时，读取指定会话的 2 条历史消息，确认 source=local_archive；
5. 只汇报客户端版本、连接状态、成功读取数量、失败原因和下一步；不要复制私人聊天正文进验收日志。

禁止自动群发、删除聊天、覆盖原始数据或把私有密钥上传。无法读取不等于没有消息。
