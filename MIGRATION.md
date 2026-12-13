# 从既有环境迁移

保留原 ChatArchive、ChatArchiveOffline、Weport、WeFlow CLI、NewNapCat/NapCat/QCE 和旧离线 ZIP。新版不是覆盖式更新。
- 常用原入口：03-WeChat-Weport.cmd、04-WeChat-WeFlow-CLI.cmd、05-WeChat-Archive.cmd、06-QQ-Archive.cmd、07-QQ-Exporter.cmd。
- 旧工作台：ChatArchive.cmd / Install-ChatArchive.cmd；保留 GUI、导入和索引能力。
- 原 mcp/ 下 server.py、run_service.py、start_desktop.ps1、recover_chatarchive.ps1、register_wac.py、wechat_readiness.py、desktop_probe.py、profile 修复、测试和本机自启动保持原样。含固定账号的恢复脚本不宜直接迁移。本仓库以可移植扫描、手动确认启动、模板生成、显式授权替代。
- 原 scripts 中 QQ 离线查看器、微信索引构建、QQ 联系人导出仍由原安装保留；不要盲目复制带本机路径的原脚本。新机器使用上游导出及旧版导入流程，适配器读取 ChatArchive 标准目录结构。
- 本次发布不携带现有私人归档或第三方二进制。老版离线包保留在本机及独立 Full 包中，按第三方许可使用，不能把私人运行目录整包上传。
- 可移植 MCP 是现有 12 月适配器的去机器绑定版本：根路径、QQ 归档子路径、WeFlow CLI 路径可配置；QCE 授权只接收用户明确指定的本机应用配置文件，不自动搜索安全配置或日志。start_qq_exporter 只报告状态/提示使用现有用户确认入口，不自动执行账号启动脚本。其他读取与附件工具保留。

补充：NapCatQQ Desktop 是另一套独立安装/运行实例；扫描同时列出它与 NewNapCat/QCE。Weport 也可能存在多个安装位置，扫描优先当前运行实例（显式 -WeportRoot 优先），并保留其他已发现路径。不要任意退出、合并或重复启动不同 QQ 实例。Doctor 如果报告 0.0.0.0 监听，需核查本机防火墙和访问控制；不得直接开放公网。

新版完整发行包保留原 v1.4.0 ZIP（未修改），旧源码放入 legacy/；源代码版与完整发行包分开。旧版已有空索引目录 exports/QQ/current 与新版历史目录兼容；新适配器明确报告缺失索引，支持 stdio。旧启动和用户现有账号运行配置保持不变。
