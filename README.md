# sunempty

sunempty 的个人 Hugo 博客，记录 Web 安全、CTF、技术学习与生活。

- 使用 Hugo FixIt 原生简约主题，默认深灰背景，支持浅色切换和移动端。
- 首页显示圆形头像、sunempty、Keep Fighting.、社交图标和可分页的文章列表。
- 原生站内全文搜索、归档、分类标签、RSS，以及适配 WordPress HTML 的文章目录、代码复制、图片查看。
- WordPress 公开文章保持旧 URL；图片本地留存；友链与公开评论存档可独立维护。
- 页脚显示备案、运行时间和接续迁移数据的累计访问量；文章阅读量同样保留原有数字并继续累加。
- 仅在原生 FixIt 上调整字号和头像尺寸，并添加迁移兼容层。

## 本地运行

Hugo Extended 0.152.2、Go 1.24.4。

```sh
hugo server --bind 127.0.0.1 --port 1313 --environment production --renderToMemory --disableFastRender -D
```

## 构建与检查

```sh
python3 -m venv .venv
.venv/bin/pip install -r scripts/requirements.txt
hugo --environment production --gc --minify --cleanDestinationDir --panicOnWarning
.venv/bin/python scripts/verify_site.py --maintenance
```

GitHub Actions 对 PR 构建并验证，`main` 更新后部署 Pages。

日常维护使用 `--maintenance`；不带参数时，会在本机迁移快照存在的情况下额外审计旧正文和原始媒体。当前本地分支名与远端 `main` 不同，发布使用 `git push origin HEAD:main`。

## 维护文档

- [博客使用完整指南：从写文章、放图片到推送发布及各页面维护](docs/博客使用完整指南.md)
- [完整指南的离线 HTML 阅读版](docs/博客使用完整指南.html)
- [日常写作](docs/日常写作.md)
- [迁移、验收与回滚](docs/迁移与回滚.md)

迁移原始资料保存在被 Git 忽略的 `migration/inbox/`，审计结果位于 `migration/reports/`。完整服务器备份和数据库备份请另存私人存储；正式域名切换应在备份与验收完成后进行。

基于 [Hugo](https://gohugo.io/) 与 [FixIt](https://github.com/hugo-fixit/FixIt)。主题模块和构建版本固定，更新应手动验证后再应用。
