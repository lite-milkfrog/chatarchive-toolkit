# 验收记录（2026-12-13）

- Scan：通过，发现当前 ChatArchive、旧离线工作台、两个 Weport 安装、WeFlow CLI、NapCatQQ Desktop、NewNapCat/QCE。
- Configure：通过，生成本地模板且 Weport token 保持占位符，未修改用户现有 MCP 配置。
- Doctor：通过，四个现有服务端口在线；旧工作台未运行。QCE 监听地址非仅回环，建议检查访问控制，不在本次改动。
- 现有 ChatArchive connection_status / archive_status：成功；Weport list_sessions(limit=1)：成功。未保留联系人或聊天正文。
- 可移植 MCP：Python 编译、临时空目录导入、未配置 QCE 授权失败状态检查通过。
- 尚未验收：全新机器安装、首次授权、QQ/微信指定会话实际消息读取、全部历史/媒体覆盖、用户实际点击各启动入口。不得据此宣称全量或端到端完成。
- 首次扫描发现非交互运行环境 LOCALAPPDATA 缺失，已增加空值检查；后续扫描改为优先运行中的 Weport，保留其他实例，不改现有运行状态。
