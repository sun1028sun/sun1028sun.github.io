#!/usr/bin/env python3
"""Render the Markdown maintenance guide as a standalone, offline HTML file."""
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/博客使用完整指南.md"
OUTPUT = SOURCE.with_suffix(".html")

LAYOUT = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>sunempty 博客使用完整指南</title>
  <style>
    :root { color-scheme: light dark; --bg:#fafaf8; --panel:#f1f2ef; --text:#252a30;
      --muted:#626b75; --line:#dde1e3; --link:#205b96; --code:#edf0f2; }
    @media (prefers-color-scheme: dark) {
      :root { --bg:#1c1d1f; --panel:#242629; --text:#e5e7eb; --muted:#a3aab3;
        --line:#3c4148; --link:#99c5f2; --code:#2a2d31; }
    }
    * { box-sizing:border-box; }
    html { scroll-padding-top:24px; }
    body { margin:0; background:var(--bg); color:var(--text);
      font:17px/1.85 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif; }
    a { color:var(--link); text-decoration-thickness:1px; text-underline-offset:3px; }
    .shell { max-width:1480px; margin:auto; display:grid; grid-template-columns:280px minmax(0,1fr); }
    aside { position:sticky; top:0; height:100vh; overflow:auto; padding:32px 22px;
      border-right:1px solid var(--line); font-size:14px; line-height:1.6; }
    .brand { font-size:20px; margin:0 0 8px; font-weight:650; }
    .hint { color:var(--muted); margin:0 0 24px; font-size:13px; }
    aside ul { list-style:none; padding:0; margin:0; }
    aside li { margin:0 0 9px; }
    aside a { text-decoration:none; display:block; padding:3px 0; }
    main { min-width:0; max-width:1080px; padding:48px 60px 100px; }
    h1 { font-size:36px; line-height:1.35; margin:0 0 24px; letter-spacing:-.02em; }
    h2 { font-size:27px; line-height:1.5; margin:64px 0 24px; padding-top:24px;
      border-top:1px solid var(--line); }
    h3 { font-size:21px; line-height:1.6; margin:34px 0 16px; }
    p,ul,ol,table,pre,blockquote { margin-top:0; margin-bottom:20px; }
    li { margin:5px 0; }
    code { font: .89em/1.7 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
      background:var(--code); padding:2px 5px; border-radius:4px; overflow-wrap:anywhere; }
    pre { background:var(--code); padding:20px 22px; border-radius:10px; overflow:auto; }
    pre code { background:none; padding:0; overflow-wrap:normal; white-space:pre; }
    table { border-collapse:collapse; display:block; max-width:100%; overflow:auto; font-size:15px; }
    th,td { border:1px solid var(--line); padding:10px 14px; text-align:left; vertical-align:top; }
    th { background:var(--panel); }
    blockquote { border-left:3px solid var(--line); padding:4px 20px; color:var(--muted); }
    blockquote p:last-child { margin-bottom:0; }
    input[type="checkbox"] { margin-right:8px; }
    .reading-note { padding:16px 20px; margin-bottom:32px; background:var(--panel); border-radius:10px; }
    .reading-note p { margin:0; font-size:14px; color:var(--muted); }
    @media (max-width:1050px) {
      .shell { grid-template-columns:235px minmax(0,1fr); }
      main { padding:36px 30px 80px; }
    }
    @media (max-width:760px) {
      .shell { display:block; }
      aside { position:static; height:auto; border-right:0; border-bottom:1px solid var(--line); padding:24px; }
      aside nav { max-height:230px; overflow:auto; }
      main { padding:30px 20px 70px; }
      h1 { font-size:29px; } h2 { font-size:24px; } pre { padding:16px; }
    }
    @media print {
      :root { --bg:#fff; --text:#111; --muted:#444; --line:#ccc; --link:#111; --code:#f4f4f4; --panel:#f6f6f6; }
      body { font-size:11pt; } .shell { display:block; } aside,.reading-note { display:none; }
      main { max-width:none; padding:0; } h1 { font-size:24pt; } h2 { font-size:18pt; }
      h3 { font-size:14pt; } h2,h3 { break-after:avoid; } pre { white-space:pre-wrap; }
      pre code { white-space:pre-wrap; } table { display:table; width:100%; font-size:10pt; }
    }
  </style>
</head>
<body>
<div class="shell">
  <aside aria-label="章节导航">
    <p class="brand">sunempty · 使用手册</p>
    <p class="hint">离线可读 · ⌘F 搜索 · 可打印<br>命令请逐条执行，报错时先停下处理。</p>
    {{ .TableOfContents }}
  </aside>
  <main id="guide">
    <div class="reading-note"><p>第一次使用从第二章开始；日常发文看第三章；修改各页面看第十至十八章。本文对应 2026 年 12 月 10 日的项目。源文档：<a href="博客使用完整指南.md">Markdown 版本</a>。</p></div>
    {{ .Content }}
  </main>
</div>
</body>
</html>
"""


def main():
    hugo = shutil.which("hugo")
    if not hugo:
        raise SystemExit("Hugo is required to render the guide.")
    with tempfile.TemporaryDirectory(prefix="sunempty-guide-render-") as temporary:
        root = Path(temporary)
        (root / "content").mkdir()
        (root / "layouts").mkdir()
        (root / "hugo.toml").write_text(
            'baseURL = "https://sun1028.top/"\n'
            'disableKinds = ["taxonomy", "term"]\n'
            '[outputs]\nhome = ["HTML"]\n'
            '[markup.highlight]\ncodeFences = false\n'
            '[markup.goldmark.extensions]\ntable = true\ntaskList = true\n'
            '[markup.tableOfContents]\nstartLevel = 2\nendLevel = 2\n',
            encoding="utf-8",
        )
        (root / "content/_index.md").write_text(
            '---\ntitle: "sunempty 博客使用完整指南"\n---\n\n'
            + SOURCE.read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (root / "layouts/index.html").write_text(LAYOUT, encoding="utf-8")
        result = subprocess.run(
            [hugo, "--source", str(root), "--panicOnWarning"],
            check=False,
            text=True,
            capture_output=True,
        )
        if result.returncode:
            raise SystemExit(result.stdout + result.stderr)
        OUTPUT.write_bytes((root / "public/index.html").read_bytes())
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()
