"""Render a clean A4 Chinese PDF user guide for an adapted STS2 Mod + SpireAdvisor + Colab training package."""
from __future__ import annotations

import argparse
import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

BROWSER_CANDIDATES = (
    # Windows Edge / Chrome
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe")),
    Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    # macOS Edge / Chrome / Chromium
    Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
)

BROWSER_WHICH_NAMES = (
    "msedge",
    "microsoft-edge",
    "microsoft-edge-stable",
    "google-chrome",
    "google-chrome-stable",
    "chromium",
    "chromium-browser",
    "chrome",
)


def find_browser() -> Path | None:
    for p in BROWSER_CANDIDATES:
        if p.is_file():
            return p
    for name in BROWSER_WHICH_NAMES:
        found = shutil.which(name)
        if found:
            return Path(found)
    return None


def build_markdown(args: argparse.Namespace) -> str:
    return f"""# {args.mod_name}（v{args.mod_version}）使用指南

> 由 `sts2-mod-spireadvisor-colab` 技能自动生成 · 严格遵循纯单局 No-SL 评估与训练规范。

## 基本信息
- **适配角色 ID**：`{args.char_id}`
- **上游 SpireNet 版本**：`{args.spirenet_ref}`
- **Colab 运行包**：`{args.pyz_name}`
- **训练笔记本**：`{args.train_nb}`
- **盲测笔记本**：`{args.eval_nb}`
- **Windows 实战包**：`{args.advisor_zip}`

## 一、交付文件清单
| 文件名 | 用途 | 存放位置 |
| :--- | :--- | :--- |
| `{args.pyz_name}` | Linux x64 无头训练核心包（内置 .NET 9、Mod DLL、Colab 垫片） | 上传至 Google Drive `MyDrive/{args.drive_folder}/` |
| `{args.train_nb}` | Google Colab 自动化训练与实时可视化胜率看板笔记本 | 在 Google Colab 打开运行 |
| `{args.eval_nb}` | 500 局全新随机种子纯单局 No-SL 盲测笔记本（Colab / Kaggle） | 在 Colab 或 Kaggle 打开运行 |
| `{args.advisor_zip}` | 已适配本 Mod 的最新版 Windows SpireAdvisor 实战助手 | 解压/安装至本地 STS2 游戏 `mods/` 目录 |

## 二、第一步：在 Google Colab 上启动无头训练
1. 打开 Google Drive，新建目录 `MyDrive/{args.drive_folder}/`，把 `{args.pyz_name}` 上传进去（默认纯白板从零开始训练；仅在续训旧版 Mod 权重或显式指定热启动时才需放入 `.pt`）。
2. 用 Google Colab 打开 `{args.train_nb}`，点击菜单 **Runtime → Change runtime type**，选择 **L4 GPU**（推荐，T4 也可运行）。
3. 顺序执行 **第 1 格（挂载网盘 & 查硬件）→ 第 2 格（配置路径）→ 第 3 格（`--check` 自检）**，确认通过后运行 **第 4 格** 在后台启动训练并内嵌实时可视化胜率面板。
4. 运行并**保持第 5 格（`tail -f` 日志跟踪）一直处于运行状态**——这一格的作用是保持前端活跃，**防止 Google Colab 因约 90 分钟无交互而自动断连并回收虚拟机**；因第 4 格已使用 `setsid nohup`，手动停止第 5 格不会杀死后台训练。
5. 每次关机或接近 12 小时上限前，先停止第 5 格，再运行 **第 6 格（`--stop`）**，等待检查点、导出权重、`exit_bank/` 与评估记录完整同步回 Google Drive。

## 三、第二步：用 Colab 跑 500 局盲测（可选 Kaggle 免费 GPU）
1. **默认方式（Google Colab）**：直接用 Google Colab 打开 `{args.eval_nb}`，挂载同一个 Google Drive，选择要测的权重（`*-SpireNet.pt` 或 `*-Best.pt`）即可在 Colab GPU 上执行 500 局全新随机种子无 SL 盲测，查看严格胜率、有效胜率、95% 置信区间与致死敌人 Top 5。
2. **可选方式（Kaggle，如需不中断 Colab 训练）**：若另外生成了 Kaggle 版盲测笔记本，可将权重与 `{args.pyz_name}` 传为 Kaggle Private Dataset，选 **GPU T4 x2** 后点 **Save Version → Save & Run All** 后台跑完（关浏览器不受影响）。

## 四、第三步：把训练好的模型装进本地 Windows 游戏（SpireAdvisor）
1. 解压或安装 `{args.advisor_zip}` 到本地《杀戮尖塔 2》的 `mods/` 目录，与 Mod 本体一并启用。
2. 将从 Google Drive 下载的最新 `.pt` 权重放入 SpireAdvisor 的模型目录（游戏内按设置面板里的「模型目录」按钮可直接打开）。
3. 在游戏内打开 SpireAdvisor 设置面板 → 点击「重启服务」→ 在模型列表中选择刚放入的 `.pt` 权重即可。
"""


def build_html(args: argparse.Namespace) -> str:
    e = html.escape
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{e(args.mod_name)} — SpireAdvisor 与 Colab 无头训练操作指南</title>
<style>
  @page {{ size: A4 portrait; margin: 14mm 14mm 14mm 14mm; }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", sans-serif;
    color: #0f172a;
    font-size: 10.5pt;
    line-height: 1.62;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .banner {{
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 65%, #312e81 100%);
    color: #fff;
    border-radius: 12px;
    padding: 18px 22px;
    margin-bottom: 16px;
  }}
  .banner h1 {{ margin: 0 0 6px; font-size: 18pt; }}
  .banner p {{ margin: 0; font-size: 9.8pt; color: #cbd5e1; }}
  .meta-grid {{
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 8px;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 10px;
    padding: 10px 14px;
    margin-bottom: 16px;
    font-size: 9.5pt;
  }}
  .meta-grid b {{ color: #1e293b; }}
  h2 {{
    font-size: 13pt;
    color: #1e3a8a;
    border-left: 4px solid #2563eb;
    padding-left: 10px;
    margin: 18px 0 8px;
    page-break-after: avoid;
  }}
  h3 {{ font-size: 10.8pt; color: #0f172a; margin: 10px 0 4px; page-break-after: avoid; }}
  ol, ul {{ margin: 4px 0 10px 18px; padding: 0; }}
  li {{ margin-bottom: 4px; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 1px 5px;
    font-size: 9.2pt;
    color: #0f172a;
  }}
  .box {{
    background: #eff6ff;
    border: 1px solid #bfdbfe;
    border-radius: 8px;
    padding: 10px 13px;
    margin: 10px 0;
    font-size: 9.6pt;
  }}
  .warn {{
    background: #fefce8;
    border: 1px solid #fde047;
    border-radius: 8px;
    padding: 10px 13px;
    margin: 10px 0;
    font-size: 9.6pt;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px;
    font-size: 9.4pt;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 6px 8px;
    text-align: left;
  }}
  th {{ background: #1e293b; color: #fff; }}
  tr {{ page-break-inside: avoid; }}
  .footer {{
    margin-top: 18px;
    padding-top: 8px;
    border-top: 1px solid #e2e8f0;
    font-size: 8.8pt;
    color: #64748b;
  }}
</style>
</head>
<body>
  <div class="banner">
    <h1>{e(args.mod_name)}（v{e(args.mod_version)}）</h1>
    <p>SpireAdvisor 适配 + Google Colab 无头强化学习训练 + 500 局盲测 操作指导书</p>
  </div>

  <div class="meta-grid">
    <div><b>适配角色 ID：</b><code>{e(args.char_id)}</code></div>
    <div><b>上游 SpireNet 版本：</b><code>{e(args.spirenet_ref)}</code></div>
    <div><b>Colab 运行包：</b><code>{e(args.pyz_name)}</code></div>
    <div><b>训练笔记本：</b><code>{e(args.train_nb)}</code></div>
    <div><b>盲测笔记本：</b><code>{e(args.eval_nb)}</code></div>
    <div><b>Windows 实战包：</b><code>{e(args.advisor_zip)}</code></div>
  </div>

  <h2>一、交付文件清单（先核对再上传）</h2>
  <table>
    <thead>
      <tr><th>文件名</th><th>用途</th><th>存放位置</th></tr>
    </thead>
    <tbody>
      <tr><td><code>{e(args.pyz_name)}</code></td><td>Linux x64 无头训练核心包（内置 .NET 9、Mod DLL、Colab 垫片）</td><td>上传至 Google Drive <code>MyDrive/{e(args.drive_folder)}/</code></td></tr>
      <tr><td><code>{e(args.train_nb)}</code></td><td>Google Colab 自动化训练与实时可视化胜率看板笔记本</td><td>在 Google Colab 打开运行</td></tr>
      <tr><td><code>{e(args.eval_nb)}</code></td><td>500 局全新随机种子纯单局 No-SL 盲测笔记本（默认 Colab 版，按需可选 Kaggle 版）</td><td>在 Google Colab（或可选 Kaggle）打开运行</td></tr>
      <tr><td><code>{e(args.advisor_zip)}</code></td><td>已适配本 Mod 的最新版 Windows SpireAdvisor 实战助手</td><td>解压/安装至本地 STS2 游戏 <code>mods/</code> 目录</td></tr>
    </tbody>
  </table>

  <h2>二、第一步：在 Google Colab 上启动无头训练</h2>
  <ol>
    <li>打开 Google Drive，新建目录 <code>MyDrive/{e(args.drive_folder)}/</code>，把 <code>{e(args.pyz_name)}</code> 上传进去（默认纯白板从零开始训练；仅在续训旧版 Mod 权重或显式指定热启动时才需放入 <code>.pt</code>）。</li>
    <li>用 Google Colab 打开 <code>{e(args.train_nb)}</code>，点击菜单 <b>Runtime → Change runtime type</b>，选择 <b>L4 GPU</b>（12 vCPU / 22 GB 显存，性价比最高；T4 也可跑但较慢）。</li>
    <li>按顺序运行 <b>Cell 1（挂载网盘）→ Cell 2（确认路径）→ Cell 3（环境自检 <code>--check</code>）</b>，看到 <code>[CHECK] Setup OK.</code> 即说明 .NET 9、原生扩展、Mod 与权重校验全部通过。</li>
    <li>运行 <b>第 4 格</b> 在后台启动训练并内嵌实时可视化胜率面板，再运行并<b>保持第 5 格（<code>tail -f</code>）持续运行</b>——<b>第 5 格的核心作用是保持前端活跃，防止 Google Colab 因约 90 分钟无交互而自动断开并回收虚拟机</b>（因第 4 格使用 <code>setsid nohup</code>，停止第 5 格不会杀死后台训练）。</li>
    <li><b>安全暂停与同步</b>：每次关机或接近 12 小时上限前，先停止第 5 格，再运行 <b>第 6 格（<code>--stop</code>）</b>，等待其将 <code>ckpt/latest.pt</code>、导出权重、<code>exit_bank/</code> 与评估记录完整同步回 Google Drive。</li>
  </ol>

  <div class="warn">
    <b>Colab Pro 防掉线提示：</b>Colab Pro 单次运行上限 12 小时，浏览器断联超过 ~90 分钟会被回收机器。挂机时请保持浏览器标签页在线、Windows 电源设置「主机进入睡眠」设为从不（允许关闭显示器）。若中途意外断连，重连后直接重跑 Cell 1～5 即可从 Drive 自动恢复 <code>ckpt/latest.pt</code> 与 <code>exit_bank/</code> 续训。
  </div>

  <h2>三、第二步：如何看懂实时看板与关键指标</h2>
  <ul>
    <li><b>训练滚动胜率（绿线）</b>：带随机探索采样的近期 2000 局胜率；每次重启进程后会短暂归零并剧烈波动（短命败局先结算），属正常统计现象，不影响权重本身。</li>
    <li><b>固定 64 局胜率（黄线）</b>：纯单局 No-SL、EMA 贪心策略在固定 64 个种子上的成绩，用于“防学崩监护”和自动保存历史最佳快照 <code>Best.pt</code>；但 64 局单轮误差约 ±10%，<b>不能替代大样本盲测</b>。</li>
    <li><b>ExIt 缓冲</b>：后台树搜索老师产出的显著纠错样本数；攒满 32 条后正式开启 ExIt 蒸馏，同步存入 Google Drive 的 <code>exit_bank/</code>。</li>
  </ul>

  <h2>四、第三步：500 局全新随机种子盲测（默认 Colab，可选 Kaggle）</h2>
  <ol>
    <li><b>默认方式（Google Colab）</b>：在 Google Colab 中打开 <code>{e(args.eval_nb)}</code>，挂载同一个 Google Drive，指定要评测的权重（<code>*-SpireNet.pt</code> 或 <code>*-Best.pt</code>），运行全部单元格即可完成 500 局纯单局 No-SL 盲测，输出严格胜率、有效胜率、95% Wilson 置信区间与致死敌人 Top 5。</li>
    <li><b>可选方式（Kaggle 免费 GPU，不中断 Colab 训练）</b>：如另外生成了 Kaggle 版盲测笔记本，可将权重与 <code>{e(args.pyz_name)}</code> 一起建为 Kaggle Private Dataset，选 <b>GPU T4 x2</b> 后点击 <b>Save Version → Save &amp; Run All</b> 后台跑完（关浏览器不受影响）。</li>
  </ol>

  <h2>五、第四步：把训练好的模型装进本地 Windows 游戏（SpireAdvisor）</h2>
  <ol>
    <li>解压或安装 <code>{e(args.advisor_zip)}</code> 到本地《杀戮尖塔 2》的 <code>mods/</code> 目录，确保与 Mod 本体一并启用。</li>
    <li>将从 Google Drive 下载的最新权重 <code>.pt</code> 放入 SpireAdvisor 的模型目录（游戏内按设置面板里的「模型目录」按钮可直接打开）。</li>
    <li>在游戏内打开 SpireAdvisor 设置面板 → 点击「<b>重启服务</b>」等待左上角显示「本地 AI 已就绪」→ 在模型列表中选择你刚放入的 <code>.pt</code> 权重即可实时获得出牌/选牌建议或自动爬塔。</li>
  </ol>

  <div class="box">
    <b>常见排错速查：</b><br>
    • <b>游戏内切换模型报 <code>ModelConfig: unknown keys</code></b>：说明游戏里还是旧版 SpireAdvisor 服务端，请覆盖更新为本次打包的 <code>{e(args.advisor_zip)}</code> 后点「重启服务」。<br>
    • <b>同一台 Colab 虚拟机覆盖了新版 <code>.pyz</code> 但未生效</b>：在 Terminal 执行 <code>rm -f /content/*/.unpacked_*</code> 后重跑 Cell 3 触发重新解压。<br>
    • <b>Kaggle 无法选择 GPU</b>：请先在 Kaggle Account Settings 完成手机号验证并退出重登刷新缓存。
  </div>

  <div class="footer">
    由 <code>sts2-mod-spireadvisor-colab</code> 技能自动生成 · 严格遵循纯单局 No-SL（无偷看抽牌堆、无 SL）评估与训练规范。
  </div>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description="Render Chinese A4 PDF guide and README.md for an adapted STS2 Mod")
    ap.add_argument("--mod-name", required=True)
    ap.add_argument("--mod-version", required=True)
    ap.add_argument("--char-id", required=True)
    ap.add_argument("--spirenet-ref", default="YuuLuo/spirenet@main")
    ap.add_argument("--drive-folder", default="STS2ModSpireNet")
    ap.add_argument("--pyz-name", required=True)
    ap.add_argument("--train-nb", required=True)
    ap.add_argument("--eval-nb", required=True)
    ap.add_argument("--advisor-zip", required=True)
    ap.add_argument("--out-pdf", type=Path, required=True)
    ap.add_argument("--out-readme", type=Path, default=None, help="Optional README.md path (defaults to <out-pdf dir>/README.md)")
    args = ap.parse_args()

    args.out_pdf.parent.mkdir(parents=True, exist_ok=True)
    readme_path = args.out_readme or (args.out_pdf.parent / "README.md")
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text(build_markdown(args), encoding="utf-8")
    print(f"Built README guide: {readme_path} ({readme_path.stat().st_size:,} bytes)")

    html_str = build_html(args)
    browser = find_browser()
    if browser is None:
        fallback_html = args.out_pdf.with_suffix(".html")
        fallback_html.write_text(html_str, encoding="utf-8")
        raise FileNotFoundError(
            "No headless Chromium/Edge/Chrome executable found for PDF rendering. "
            f"Wrote printable HTML fallback to {fallback_html} and README to {readme_path}."
        )

    with tempfile.TemporaryDirectory() as td:
        hp = Path(td) / "guide.html"
        hp.write_text(html_str, encoding="utf-8")
        subprocess.run(
            [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={args.out_pdf}",
                hp.as_uri(),
            ],
            check=True,
        )

    if not args.out_pdf.is_file() or args.out_pdf.stat().st_size == 0:
        raise RuntimeError(f"PDF rendering produced an empty or missing file: {args.out_pdf}")
    header = args.out_pdf.read_bytes()[:5]
    if header != b"%PDF-":
        raise RuntimeError(f"Rendered file does not have a valid %PDF- header: {args.out_pdf}")
    print(f"Built PDF guide ({browser.name}): {args.out_pdf} ({args.out_pdf.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
