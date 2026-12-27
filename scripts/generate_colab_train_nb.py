"""Generate the standardized 6-cell Google Colab training notebook with embedded live dashboard."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def _code_cell(lines: list[str]) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": lines,
    }


def _md_cell(lines: list[str]) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": lines,
    }


def build_notebook(args: argparse.Namespace) -> dict:
    slug = args.slug
    log_path = f"/content/{slug}_train.log"
    init_block = (
        f"INIT_PT   = DRIVE_DIR / '{args.init_pt}'\n"
        f"assert INIT_PT.is_file(), f'未找到初始权重 {{INIT_PT}}'\n"
        f"INIT_ARG  = f'--init \"{{INIT_PT}}\" '\n"
        if args.init_pt
        else "INIT_PT   = None\nINIT_ARG  = ''\n"
    )
    init_note = (
        f"- **初始权重（热启动）**：`MyDrive/{args.drive_folder}/{args.init_pt}`（若存档目录已有 `ckpt/latest.pt` 则自动续训，不会覆盖）\n"
        if args.init_pt
        else "- **初始权重**：从零随机初始化训练（若存档目录已有 `ckpt/latest.pt` 则自动续训）\n"
    )

    cells = [
        _md_cell([
            f"# 杀戮尖塔 2 · {args.mod_name}（v{args.mod_version}）Colab 无头强化学习训练\n",
            "\n",
            f"- **适配角色 ID**：`{args.char_id}`\n",
            f"- **Colab 运行包**：`MyDrive/{args.drive_folder}/{args.pyz_name}`\n",
            init_note,
            f"- **独立存档目录**：`MyDrive/{args.drive_folder}/{args.save_subdir}/`（定期自动同步 `ckpt/latest.pt`、导出权重、`metrics.jsonl`、`evaluations/`、`exit_bank/`）\n",
            "- **实时可视化胜率面板**：第 4 格内嵌 6 项核心 KPI + 双曲线胜率/楼层图，并支持点击右上角「原生详细报告 ↗」查看完整指标\n",
            "- **防掉线说明**：第 5 格持续输出日志用于保持前端活跃，**防止 Google Colab 因约 90 分钟无交互而自动断开并回收虚拟机**；第 4 格已使用 `setsid nohup` 启动后台训练，手动停止第 5 格不会杀死训练进程\n",
            "\n",
            f"> 请先将 `{args.pyz_name}` 上传到 Google Drive 的 `MyDrive/{args.drive_folder}/`，再选择 **L4 GPU**（推荐，T4 也可运行）顺序执行第 1–5 格。\n",
        ]),
        _code_cell([
            "# 1. 挂载 Google Drive 并检查 GPU / CPU 硬件\n",
            "from google.colab import drive\n",
            "drive.mount('/content/drive')\n",
            "\n",
            "import os, torch\n",
            "assert torch.cuda.is_available(), '未检测到 GPU，请先在 Runtime -> Change runtime type 中选择 L4 / T4 GPU'\n",
            "p = torch.cuda.get_device_properties(0)\n",
            "print(f'GPU: {p.name} | VRAM: {p.total_memory/1024**3:.1f} GB | BF16: {torch.cuda.is_bf16_supported()} | vCPU: {os.cpu_count()}')\n",
        ]),
        _code_cell([
            "# 2. 配置训练路径与参数\n",
            "from pathlib import Path\n",
            "\n",
            f"DRIVE_DIR   = Path('/content/drive/MyDrive/{args.drive_folder}')\n",
            f"PYZ_PATH    = DRIVE_DIR / '{args.pyz_name}'\n",
            f"WORK_DIR    = Path('/content/{slug}_work')\n",
            f"SAVE_DIR    = DRIVE_DIR / '{args.save_subdir}'\n",
            f"EXTRA_FLAGS = '{args.extra_flags}'\n",
            init_block,
            "assert PYZ_PATH.is_file(), f'未找到运行包 {PYZ_PATH}，请确认已上传至 Google Drive'\n",
            "SAVE_DIR.mkdir(parents=True, exist_ok=True)\n",
            "print('训练包就绪:', PYZ_PATH.name, '| 存档目录:', SAVE_DIR)\n",
        ]),
        _code_cell([
            "# 3. 环境自检（校验 .NET 9、原生扩展、Mod 宿主与权重配置）\n",
            "!python -u \"{PYZ_PATH}\" {INIT_ARG}--work-dir \"{WORK_DIR}\" --drive-dir \"{SAVE_DIR}\" {EXTRA_FLAGS} --check\n",
        ]),
        _code_cell([
            "# 4. 后台启动训练 + 内嵌实时可视化胜率面板\n",
            f"PORT = {args.port}\n",
            "import subprocess, time\n",
            "from google.colab import output\n",
            "\n",
            f"log_path = '{log_path}'\n",
            "cmd = (\n",
            "    f'setsid nohup python -u \"{PYZ_PATH}\" {INIT_ARG}'\n",
            "    f'--work-dir \"{WORK_DIR}\" --drive-dir \"{SAVE_DIR}\" --port {PORT} {EXTRA_FLAGS} '\n",
            "    f'>> {log_path} 2>&1 < /dev/null &'\n",
            ")\n",
            "subprocess.run(cmd, shell=True, check=True)\n",
            "time.sleep(8)\n",
            "print('后台训练已启动！下方为实时可视化胜率面板（每 15 秒自动刷新，可点击右上角查看原生详细报告）：')\n",
            "output.serve_kernel_port_as_iframe(PORT, path='/dashboard.html', height='780')\n",
        ]),
        _code_cell([
            "# 5. 持续跟踪日志（重要：保持此格一直运行，用于防止 Colab 约 90 分钟空闲断连并回收虚拟机；停止此格不会杀死后台训练）\n",
            f"!tail -n 40 -f {log_path}\n",
        ]),
        _code_cell([
            "# 6. 安全暂停并同步全部存档到 Google Drive（关机或接近 12 小时上限前先停掉第 5 格，再运行此格）\n",
            "!python -u \"{PYZ_PATH}\" --work-dir \"{WORK_DIR}\" --stop\n",
            "!sleep 15 && ls -lh \"{SAVE_DIR}\"\n",
        ]),
    ]

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {
                "name": "python",
                "version": "3.11",
            },
            "accelerator": "GPU",
        },
        "cells": cells,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate standardized 6-cell Colab training notebook")
    ap.add_argument("--mod-name", required=True)
    ap.add_argument("--mod-version", required=True)
    ap.add_argument("--char-id", required=True)
    ap.add_argument("--slug", required=True, help="Short ASCII slug used for work dir & log file")
    ap.add_argument("--drive-folder", required=True)
    ap.add_argument("--save-subdir", default="runs_main")
    ap.add_argument("--pyz-name", required=True)
    ap.add_argument("--init-pt", default="", help="Optional initial base .pt filename inside drive-folder")
    ap.add_argument("--extra-flags", default="")
    ap.add_argument("--port", type=int, default=6019)
    ap.add_argument("--out-ipynb", type=Path, required=True)
    args = ap.parse_args()

    nb = build_notebook(args)
    args.out_ipynb.parent.mkdir(parents=True, exist_ok=True)
    args.out_ipynb.write_text(json.dumps(nb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Built Colab training notebook: {args.out_ipynb} ({args.out_ipynb.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
