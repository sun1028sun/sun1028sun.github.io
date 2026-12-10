# sun1028.top 域名与 RSS 切换

正式地址设为 https://sun1028.top/。站主已授权整体发布，GitHub 端采用本仓库的 Actions 工作流部署并绑定正式域名；DNS 需按下述步骤切换，原 WordPress 保留。域名和 HTTPS 是否已生效，以实际核验结果为准。

## 域名

公开 NS 为 dns21.hichina.com 与 dns22.hichina.com，对应阿里云解析。

确认外观后，先发布并验收 GitHub Pages，再在仓库 Settings → Pages 中绑定 sun1028.top，完成域名验证，最后切换 DNS。GitHub Actions 发布方式通过 Pages 设置绑定域名，不依靠 CNAME 文件。

在阿里云解析中保存现有记录后，替换网站使用的根域名 A 记录，并为 www 设置 CNAME：

| 类型 | 主机记录 | 记录值 |
| --- | --- | --- |
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| CNAME | www | sun1028sun.github.io |

同名且仍指向旧服务器的 A、AAAA 或 CNAME 需要协调替换，邮件 MX、验证 TXT 等其他用途记录保持原状。域名验证 TXT 使用 GitHub 实际提供的值。

解析生效并取得证书后开启 Enforce HTTPS，验证正式域名下的首页、文章、图片、RSS、站点地图与旧路径。保留原服务器和 DNS 记录以便回滚。

本机代理可能给普通 DNS 查询返回 198.18.0.0/15 的映射地址；不将此类地址当作旧服务器地址。公开 DNS over HTTPS 的查询结果记录在被 Git 忽略的 migration/reports/dns-before-switch.json；实际切换前仍需保存控制台完整解析列表。

## RSS

新订阅地址为 https://sun1028.top/index.xml，首页 RSS 图标保持站内链接。文章链接、feed self 链接、canonical 和 sitemap 使用正式域名。

公开文章在 data/wordpress_guids.json 中保留 WordPress 的原始 GUID；它是条目标识，不作为阅读地址，文章阅读链接仍指向 sun1028.top。重新运行迁移脚本会同步更新这些公开标识。

现有 WordPress 订阅入口为 https://sun1028.top/feed/。如需让已有订阅自动迁移，应在支持 HTTP 重定向的服务层把 /feed/ 与 /feed 指向 /index.xml（301）。GitHub Pages 的 HTML meta refresh 不能视为适用于所有 RSS 阅读器的 HTTP 重定向。仅使用 GitHub Pages 时，需要告知订阅者更新为 /index.xml；旧入口的无缝兼容方案仍需在最终切换前确定。

参考：[GitHub 自定义域名](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)、[GitHub 域名验证](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)、[Hugo baseURL](https://gohugo.io/configuration/all/#baseurl)。
