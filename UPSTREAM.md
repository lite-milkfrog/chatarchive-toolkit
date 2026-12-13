# 上游依赖与复用

以下版本来自既有 v1.4.0 物料清单，不声称是最新。安装前查上游 Releases 和兼容说明，核对签名/校验和，不自动下载不明来源二进制。许可文件保留在旧包；本仓库仅引用原项目，不重复分发其安装器。

| 组件 | 原包记录版本 | 来源 |
|---|---|---|
| QQ Chat Exporter (QCE) | 6.4.3 | https://github.com/shuakami/qq-chat-exporter |
| NapCatQQ | 4.18.42（原 QCE 所带） | https://github.com/NapNeko/NapCatQQ |
| Weport | 1.3.0 | https://github.com/Panther114/Weport |
| WeFlow CLI | 5.0.1 | https://github.com/334456777/WeFlow |

QCE/NapCat 为非官方接口；遵守平台规则，使用自己的已授权账号，不批量抓取，不自动登录或绕过访问控制。请遵循上游正常安装指引；不提供提取密钥的流程。Weport/WeFlow 使用本机已授权的数据源，正常配置后再调用。不同微信版本、配置、历史同步状态影响实际可用性。

| NapCatQQ Desktop | 本机缓存 3.5.19（仅本地记录，未比对官方哈希） | https://github.com/NapNeko/NapCatQQ-Desktop/releases |

Desktop 官方站点：https://napneko.github.io/NapCatQQ-Desktop/ ，GPL-3.0；从上游获取，不复制运行目录。旧离线载荷已按原有清单校验，完整 ZIP 为原包与新工具箱的组合。
