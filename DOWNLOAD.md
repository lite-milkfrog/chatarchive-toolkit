# 下载完整离线包

打开 [ChatArchive-Toolkit-Full.zip](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit-Full.zip)，下载原文件。完整包使用 Git LFS 保存（328.4 MB）。

也可以使用 Git LFS：

```powershell
git lfs install
git clone https://github.com/lite-milkfrog/chatarchive-toolkit.git
cd chatarchive-toolkit
git lfs pull --include="ChatArchive-Toolkit-Full.zip"
Get-FileHash .\ChatArchive-Toolkit-Full.zip -Algorithm SHA256
```

SHA256: `0586dc35822aef3c20cf2847a262dc9ca20b0439f5289bb6541f814689d0e5f2`

文件大小：328417433 bytes。

解压后，双击 `Install.cmd`。在线仓库的 [README](README.md) 和 [Agent 指南](AGENTS.md) 是最新配置入口；完整离线包保留已验证的 v1.5.0 安装快照。

只需要扫描和配置已有环境？直接下载 [轻量工具包](https://github.com/lite-milkfrog/chatarchive-toolkit/blob/main/ChatArchive-Toolkit.zip)。
