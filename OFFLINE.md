# 完整离线底座 + 新工具箱
完整 ZIP 包含原 v1.4.0 离线 ZIP（未改动，含原 QCE 两种包、安装器、Weport、WeFlow CLI、旧 GUI、打包 MCP、许可证）以及本版统一启动、扫描、配置、现代 MCP 源码。原版源码另置 legacy/ 供审查。
1. 解压完整 ZIP 到独立文件夹。新机双击 Install.cmd 或 InstallOffline.cmd，先验证 SHA256 再安装，不覆盖已有目录、不自动启动 QQ/微信。
2. 安装后通过旧 ChatArchive 快捷方式使用图形工作台，或运行 Scan.cmd、Configure.cmd。旧 MCP 支持 stdio，配置已生成。
3. 如需新适配器的实时功能，安装 Python 3.10+ 后 InstallAdapter.cmd（依赖安装可能需联网），再 Configure.cmd 选择 chatarchive_portable stdio；它与旧 MCP 可按名称并存。已有原生 WAC 服务优先复用，不重复监听端口。
4. NapCatQQ Desktop 是额外独立工具，官方来源 https://github.com/NapNeko/NapCatQQ-Desktop/releases 。本机缓存 MSI 3.5.19 未做官方哈希比对，保留在原目录，不将未确认来源的安装器再发布；新机从官方取得。正常授权和 QQ/微信客户端仍由用户完成。
5. 本机实际运行 QCE 插件版本 6.3.2；旧底座标称 6.4.3。Weport.exe、app.asar、MCP bridge、WeFlow CLI 的 SHA256 与当前运行/安装副本相符。兼容性以实际运行验收为准。
6. 不包含真实聊天、账号、凭据、已登录客户端、微信数据库或当前机器运行配置。第三方软件不得用于违反上游许可或平台规则的用途。
