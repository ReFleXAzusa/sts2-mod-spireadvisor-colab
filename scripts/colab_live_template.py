"""Reusable live visual win-rate dashboard template for STS2 Mod SpireNet on Google Colab & local browsers.

Copy into your Colab .pyz package as `colab_live.py` and call:
    start(run_dir, port=6019, init_v=0, mod_badge="MOD · A10 · 19M", mod_title="Mod No-SL SpireNet 训练监控")
"""
from __future__ import annotations

import html
import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE_TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
  :root{--bg:#0b1320;--card:#132032;--border:#25384e;--text:#eef4fc;--muted:#8fa9c2;--teal:#54dfc6;--amber:#ffbd68;--blue:#69a9ff;--rose:#ff7a90}
  *{box-sizing:border-box}
  body{margin:24px auto;padding:0 20px;max-width:1160px;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
  header{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
  .badge{background:#1b3248;border:1px solid #2d4c68;color:var(--teal);padding:3px 10px;border-radius:999px;font-weight:700;font-size:13px}
  header a{margin-left:auto;color:var(--muted);text-decoration:none;border:1px solid var(--border);padding:5px 12px;border-radius:8px}
  header a:hover{color:var(--text);border-color:var(--teal)}
  h1{margin:6px 0 4px;font-size:24px;font-weight:700}
  #status{color:var(--muted);font-size:13px;margin-bottom:16px}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:12px;margin-bottom:16px}
  .kpi{background:var(--card);border:1px solid var(--border);padding:14px 16px;border-radius:12px}
  .kpi small{color:var(--muted);display:block;font-size:12px}
  .kpi strong{display:block;font-size:24px;margin-top:4px;font-variant-numeric:tabular-nums}
  .kpi strong.teal{color:var(--teal)}
  .kpi strong.amber{color:var(--amber)}
  figure{background:var(--card);border:1px solid var(--border);padding:18px;border-radius:14px;margin:14px 0}
  .legend{display:flex;gap:18px;flex-wrap:wrap;align-items:center;font-size:14px;margin-bottom:4px}
  .dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}
  .sub{color:var(--muted);font-size:12px;margin:0 0 10px}
  svg{width:100%;height:auto;display:block;font:12px system-ui}
</style>
</head>
<body>
<header>
  <span class="badge">__BADGE__</span>
  <span style="color:var(--muted)">__SUBTITLE__</span>
  <a href="/details" target="_blank">原生详细报告 ↗</a>
</header>
<h1 id="phase">正在读取训练指标…</h1>
<div id="status">等待首次采样</div>
<section class="grid" id="stats"></section>
<figure>
  <div class="legend">
    <span><i class="dot" style="background:var(--teal)"></i><strong>训练滚动胜率</strong></span>
    <span><i class="dot" style="background:var(--amber)"></i><strong>固定 64 局 No-SL 胜率（EMA 贪心）</strong></span>
  </div>
  <p class="sub">横轴为参数更新次数（Updates）。固定 64 局评估使用纯单局无 SL 贪心策略，完整跑完且 0 异常才计入曲线。</p>
  <div id="win"></div>
</figure>
<figure>
  <div class="legend">
    <span><i class="dot" style="background:var(--blue)"></i><strong>平均到达楼层（满层 49）</strong></span>
    <span><i class="dot" style="background:var(--rose)"></i><strong>固定 64 局平均楼层</strong></span>
  </div>
  <p class="sub">即使前期胜率波动，楼层曲线也能直观反映模型对 Mod 卡牌、遗物与事件的适应进度。</p>
  <div id="floor"></div>
</figure>
<script>
const el = id => document.getElementById(id);
const pct = x => x == null ? '—' : (x * 100).toFixed(1) + '%';
const num = (x, d=1) => x == null ? '—' : Number(x).toFixed(d);

function plot(id, series, colors, maxX, maxY, fmtY) {
  let s = '';
  const X = x => 54 + x * 890 / Math.max(1, maxX);
  const Y = y => 225 - 205 * Math.min(1, Math.max(0, y / maxY));
  for (let n = 0; n <= 4; n++) {
    const yv = maxY * n / 4, y = Y(yv), xv = maxX * n / 4;
    s += `<path d="M54 ${y} H944" stroke="#25384e" stroke-dasharray="${n? '3 3':''}"/>`;
    s += `<text x="4" y="${y+4}" fill="#8fa9c2">${fmtY(yv)}</text>`;
    s += `<text x="${X(xv)}" y="250" fill="#8fa9c2" text-anchor="middle">${Math.round(xv)}</text>`;
  }
  series.forEach((arr, i) => {
    if (!arr || !arr.length) return;
    const c = colors[i];
    const pts = arr.map(([x, y]) => `${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(' ');
    s += `<polyline fill="none" stroke="${c}" stroke-width="2.6" points="${pts}"/>`;
    const dots = i === 1 ? arr : arr.slice(-1);
    for (const [x, y] of dots) {
      s += `<circle cx="${X(x).toFixed(1)}" cy="${Y(y).toFixed(1)}" r="4.5" fill="${c}"><title>v${x} · ${fmtY(y)}</title></circle>`;
    }
  });
  el(id).innerHTML = series.some(a => a && a.length)
    ? `<svg viewBox="0 0 980 262">${s}</svg>`
    : '<div style="color:#8fa9c2;padding:24px 0">等待首批对局数据…</div>';
}

function render(d) {
  const v = d.v || 0;
  const latestWin = d.win.length ? d.win[d.win.length - 1][1] : null;
  const latestEval = d.eval.length ? d.eval[d.eval.length - 1][1] : null;
  const bestEval = d.eval.length ? Math.max(...d.eval.map(x => x[1])) : null;
  const latestFloor = d.floor.length ? d.floor[d.floor.length - 1][1] : null;
  el('phase').textContent = d.phase || '训练进行中';
  el('status').textContent = `初始权重 v${d.init_v} · ${d.status} · 已完成对局 ${d.games} · ExIt 缓冲 ${d.exit_n} · 每 15 秒自动刷新`;
  const cards = [
    ['参数更新', v, ''],
    ['训练滚动胜率', pct(latestWin), 'teal'],
    ['固定 64 局胜率', pct(latestEval), 'amber'],
    ['历史最佳 64 局', pct(bestEval), 'amber'],
    ['平均到达楼层', num(latestFloor, 1), ''],
    ['决策 / 秒', Math.round(d.speed || 0), ''],
  ];
  el('stats').innerHTML = cards.map(([k, val, cls]) =>
    `<article class="kpi"><small>${k}</small><strong class="${cls}">${val}</strong></article>`
  ).join('');
  const maxX = Math.max(4, v, ...(d.eval.map(x => x[0])));
  plot('win', [d.win, d.eval], ['#54dfc6', '#ffbd68'], maxX, 1.0, y => (y * 100).toFixed(0) + '%');
  plot('floor', [d.floor, d.eval_floor], ['#69a9ff', '#ff7a90'], maxX, 50.0, y => y.toFixed(0) + 'F');
}

async function load() {
  if (window.__STATIC_DATA__) { render(window.__STATIC_DATA__); return; }
  try {
    const d = await (await fetch('/data', {cache: 'no-store'})).json();
    render(d);
  } catch (e) {
    el('status').textContent = '连接暂时中断，等待服务恢复…';
  }
}
load();
if (!window.__STATIC_DATA__) setInterval(load, 15000);
</script>
</body>
</html>"""


def render_page_html(mod_badge: str, mod_title: str) -> str:
    return (
        PAGE_TEMPLATE.replace("__TITLE__", html.escape(f"{mod_badge} 胜率面板"))
        .replace("__BADGE__", html.escape(mod_badge))
        .replace("__SUBTITLE__", html.escape(mod_title))
    )


class DashboardReader:
    def __init__(
        self,
        run_dir: Path,
        init_v: int = 0,
        phase_running: str = "PPO 自主进化中（No-SL）",
        eval_panel_name: str | None = None,
        eval_n: int = 64,
    ):
        self.run = run_dir
        self.pos = 0
        self.lock = threading.Lock()
        self.phase_running = phase_running
        self.eval_panel_name = eval_panel_name
        self.eval_n = int(eval_n)
        self.state = {
            "init_v": int(init_v),
            "v": 0,
            "games": 0,
            "speed": 0.0,
            "exit_n": 0,
            "win": [],
            "floor": [],
            "eval": [],
            "eval_floor": [],
            "phase": "正在启动训练…",
            "status": "加载中",
        }

    def _find_eval_dir(self) -> Path | None:
        base = self.run / "evaluations"
        if not base.exists():
            return None
        if self.eval_panel_name:
            cand = base / self.eval_panel_name
            if cand.exists():
                return cand
        for sub in sorted(base.iterdir()):
            if sub.is_dir():
                return sub
        return None

    def snapshot(self) -> dict:
        with self.lock:
            metrics = self.run / "metrics.jsonl"
            if metrics.exists():
                with metrics.open("rb") as f:
                    f.seek(self.pos)
                    for line in iter(f.readline, b""):
                        if not line.endswith(b"\n"):
                            break
                        self.pos = f.tell()
                        try:
                            r = json.loads(line)
                        except ValueError:
                            continue
                        kind = r.get("kind")
                        if kind not in ("learner", "train"):
                            continue
                        v = int(r.get("updates", 0) or 0)
                        self.state["v"] = max(v, self.state["v"])
                        if kind == "learner":
                            self.state["exit_n"] = int(r.get("exit_buffer_n", self.state["exit_n"]) or 0)
                        else:
                            self.state["speed"] = float(r.get("decisions_per_s") or 0.0)
                            self.state["games"] = max(self.state["games"], int(r.get("games", 0) or 0))
                            o = next(iter((r.get("outcomes") or {}).values()), {})
                            if o.get("n"):
                                self.state["win"].append((v, float(o["win_rate"])))
                                if o.get("mean_floor") is not None:
                                    self.state["floor"].append((v, float(o["mean_floor"])))
                age = int(time.time() - metrics.stat().st_mtime)
                self.state["status"] = ("指标已停更 " if age > 120 else "指标更新于 ") + f"{age} 秒前"
                self.state["phase"] = self.phase_running

            eval_pts, eval_floors = [], []
            eval_dir = self._find_eval_dir()
            if eval_dir is not None:
                for f in eval_dir.glob("*-v*-ema-greedy.json"):
                    try:
                        r = json.loads(f.read_text(encoding="utf-8"))
                        s = r["summary"]["all"]
                        if not r.get("partial") and s["n"] == self.eval_n:
                            m = re.search(r"-v(\d+)-", f.name)
                            if not m:
                                continue
                            ver = int(m[1])
                            eval_pts.append((ver, s["wins"] / float(self.eval_n)))
                            if s.get("mean_floor") is not None:
                                eval_floors.append((ver, float(s["mean_floor"])))
                    except (ValueError, KeyError, TypeError):
                        continue
            eval_pts.sort()
            eval_floors.sort()
            self.state["eval"] = eval_pts
            self.state["eval_floor"] = eval_floors

            out = dict(self.state)
            for k in ("win", "floor"):
                a = out[k]
                if len(a) > 1500:
                    out[k] = a[:-1 : max(1, len(a) // 1500)] + a[-1:]
            return out

    def write_static(self, dst: Path, mod_badge: str = "STS2 Mod", mod_title: str = "No-SL SpireNet 训练监控") -> None:
        data = json.dumps(self.snapshot(), allow_nan=False)
        page_html = render_page_html(mod_badge, mod_title).replace(
            "</head>", f"<script>window.__STATIC_DATA__={data};</script></head>"
        )
        tmp = dst.with_suffix(".tmp")
        tmp.write_text(page_html, encoding="utf-8")
        tmp.replace(dst)


def start(
    run_dir: Path,
    port: int = 6019,
    init_v: int = 0,
    mod_badge: str = "STS2 Mod · A10 · 19M",
    mod_title: str = "No-SL SpireNet 训练监控",
    phase_running: str = "PPO 自主进化中（No-SL）",
    eval_panel_name: str | None = None,
    eval_n: int = 64,
) -> tuple[ThreadingHTTPServer, DashboardReader]:
    reader = DashboardReader(
        run_dir,
        init_v=init_v,
        phase_running=phase_running,
        eval_panel_name=eval_panel_name,
        eval_n=eval_n,
    )
    page_bytes = render_page_html(mod_badge, mod_title).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            p = self.path.partition("?")[0]
            mime = "text/html; charset=utf-8"
            if p in ("/", "/dashboard.html"):
                body = page_bytes
            elif p == "/details":
                f = run_dir / "dashboard.html"
                body = f.read_bytes() if f.exists() else "详细指标生成中，请稍后刷新。".encode("utf-8")
            elif p == "/data":
                body = json.dumps(reader.snapshot(), allow_nan=False).encode("utf-8")
                mime = "application/json"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, reader
