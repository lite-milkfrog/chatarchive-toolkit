# 可移植 MCP

InstallAdapter.cmd 建立独立 Python 环境。ChatArchive 数据根目录使用 -Root / CHATARCHIVE_HOME；默认根目录为 server.py 所在目录。按已授权上游工具导出并导入 ChatArchive 标准格式。可选 CHATARCHIVE_QQ_ARCHIVE 指定 QQ 归档目录，CHATARCHIVE_WEFLOW_EXE 指定已安装 CLI。QCE 实时读取需要用户在本机明确设置 CHATARCHIVE_QCE_AUTH_FILE 指向其正常授权的 QCE API 配置；不要打印、复制或提交文件内容；未配置时明确失败。原生现有 ChatArchive 服务无需这些迁移步骤。

HTTP 地址 127.0.0.1:8988/mcp；只有端口空闲才启动。原归档目录结构：exports/WeChat/export_index.json、exports/QQ/<选定目录>，QQ 目录含 friends.json 等原导出索引。不要用空数据伪造索引；已有旧版 GUI 可导入和同步。当前适配器保留原有工具，启动 QQ 只报告状态，实际启动由用户选定的现有入口完成。不要将该 MCP 端口暴露到公网。

可移植版本经过源码编译和静态去标识检查；实际新机首装及不同账户授权需要独立验收。优先使用已验收的原生服务。
