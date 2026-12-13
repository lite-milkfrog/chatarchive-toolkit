# 完整离线包下载

私有仓库。请先确认账号具有仓库访问权限。完整 ZIP 使用 Git LFS 保存；普通 GitHub 源码下载不保证包含 LFS 对象。可使用仓库文件页下载原文件，或者：
    
    git clone https://github.com/lite-milkfrog/chatarchive-toolkit.git
    cd chatarchive-toolkit
    git lfs pull --include="ChatArchive-Toolkit-Full.zip"

下载后核验（PowerShell）：

    Get-FileHash .\ChatArchive-Toolkit-Full.zip -Algorithm SHA256

SHA256: 0586dc35822aef3c20cf2847a262dc9ca20b0439f5289bb6541f814689d0e5f2
Bytes: 328417433

解压后阅读 README.md、OFFLINE.md、AGENTS.md，按需运行 Install.cmd、Scan.cmd、Configure.cmd、Start.cmd、Doctor.cmd。
仅含已准备的安装物料、源码及许可证，无用户聊天数据或登录配置。首次账号授权仍由用户完成。NapCatQQ Desktop 独立安装器从上游获取。
