# 验收记录（2026-12-13）

- Scan：通过，发现当前 ChatArchive、旧离线工作台、两个 Weport 安装、WeFlow CLI、NapCatQQ Desktop、NewNapCat/QCE。
- Configure：通过，生成本地模板且 Weport token 保持占位符，未修改用户现有 MCP 配置。
- Doctor：通过，四个现有服务端口在线；旧工作台未运行。QCE 监听地址非仅回环，建议检查访问控制，不在本次改动。
- 现有 ChatArchive connection_status / archive_status：成功；Weport list_sessions(limit=1)：成功。未保留联系人或聊天正文。
- 可移植 MCP：Python 编译、临时空目录导入、未配置 QCE 授权失败状态检查通过。
- 尚未验收：全新机器安装、首次授权、QQ/微信指定会话实际消息读取、全部历史/媒体覆盖、用户实际点击各启动入口。不得据此宣称全量或端到端完成。
- 首次扫描发现非交互运行环境 LOCALAPPDATA 缺失，已增加空值检查；后续扫描改为优先运行中的 Weport，保留其他实例，不改现有运行状态。


## 第二轮完整发行包验收
- 原始 v1.4.0 ZIP：287 个文件记录，286 个清单条目 SHA256 逐项校验全部通过；未改动原始载荷。
- 对照本机已安装 Weport 主程序、app.asar、MCP bridge 和 WeFlow CLI：四项 SHA256 与旧包相同。
- 独立目录安装：InstallOffline.ps1 完成 SHA256 校验、解包、原离线安装、MCP 模板生成；禁止启动真实客户端，未创建桌面快捷方式。
- 旧版独立打包 MCP --check：成功，空环境 QQ/微信索引为零，非真实消息。
- 二次安装同一非空目录：正确拒绝覆盖。
- 新适配器 4 项 synthetic-only 单测通过：空环境/缺索引、QQ 归档读取与搜索、微信归档与图片元数据、旧新 QQ 目录选择。
- 本机现有账户、程序、归档、启动项均未修改；新机账号首次登录授权、实时消息和不同客户端版本兼容性仍待实际验证。NapCatQQ Desktop 安装器原缓存不重发（来源哈希未与官方比对），保留其官方入口和扫描/启动路径。
