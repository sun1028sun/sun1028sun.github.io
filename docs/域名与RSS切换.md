# sun1028.top 域名与 RSS 切换

正式地址为 https://sun1028.top/。公开内容已通过本仓库的 Actions 工作流发布到 GitHub Pages，自定义域名已绑定。2026-12-10 已通过 Google、Cloudflare 的公开 DNS 及 GitHub Pages 域名检查：根域名四条 A 记录和 www 的 CNAME 均正确，没有冲突的根域名 AAAA 记录，也没有阻止签发的 CAA 记录。证书由 GitHub 自动申请，目前正在等待签发；签发后开启 Enforce HTTPS 并验收。原 WordPress 保留用于回滚。

## 域名

公开 NS 为 dns21.hichina.com 与 dns22.hichina.com，对应阿里云解析。

本次切换已先发布并验收 GitHub Pages，再在仓库 Settings → Pages 中绑定 sun1028.top，最后切换 DNS。GitHub Actions 发布方式通过 Pages 设置绑定域名，不依靠 CNAME 文件。Pages 的域名解析检查已通过；账户级 TXT 所有权验证是另一个独立设置，不应将两者混为一谈。

阿里云解析已配置为：

| 类型 | 主机记录 | 记录值 |
| --- | --- | --- |
| A | @ | 185.199.108.153 |
| A | @ | 185.199.109.153 |
| A | @ | 185.199.110.153 |
| A | @ | 185.199.111.153 |
| CNAME | www | sun1028sun.github.io |

同名且仍指向旧服务器的 A、AAAA 或 CNAME 需要协调替换，邮件 MX、验证 TXT 等其他用途记录保持原状。域名验证 TXT 使用 GitHub 实际提供的值。

解析生效并取得证书后开启 Enforce HTTPS，验证正式域名下的首页、文章、图片、RSS、站点地图与旧路径。保留原服务器和 DNS 记录以便回滚。

本机代理可能给普通 DNS 查询返回 198.18.0.0/15 的映射地址，且切换期间缓存可能仍将请求送往旧站。验收使用公开 DNS over HTTPS、GitHub 域名检查，并直连 GitHub Pages 的官方 IP 验证域名和 TLS。切换前记录保存在被 Git 忽略的 migration/reports/dns-before-switch.json。

## RSS

新订阅地址为 https://sun1028.top/index.xml，首页 RSS 图标保持站内链接。文章链接、feed self 链接、canonical 和 sitemap 使用正式域名。

公开文章在 data/wordpress_guids.json 中保留 WordPress 的原始 GUID；它是条目标识，不作为阅读地址，文章阅读链接仍指向 sun1028.top。重新运行迁移脚本会同步更新这些公开标识。

原 WordPress 订阅入口为 https://sun1028.top/feed/。当前新订阅地址为 /index.xml，既有订阅者需更新地址。若需要让旧订阅入口自动迁移，应在支持 HTTP 重定向的服务层把 /feed/ 与 /feed 指向 /index.xml（301）。GitHub Pages 的 HTML meta refresh 不能视为适用于所有 RSS 阅读器的 HTTP 重定向；目前尚未增加这样的服务层。

参考：[GitHub 自定义域名](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)、[GitHub 域名验证](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages)、[Hugo baseURL](https://gohugo.io/configuration/all/#baseurl)。
