# sts2-mod-spireadvisor-colab

[简体中文](README.md) | **English**

An Agent Skill for **Slay the Spire 2 (STS2)** character/content mods: submit any STS2 mod (`.zip` or folder) to guide an AI coding agent through automatically pulling the latest [SpireNet / SpireAdvisor](https://github.com/YuuLuo/spirenet) from GitHub, adapting the mod to the headless simulator (`SpireHost`) and `SpireAdvisor`, packaging a self-contained Google Colab (and optional Kaggle) headless RL training & blind-evaluation kit (`.pyz` + `.ipynb`), and generating a step-by-step Chinese A4 PDF user guide and companion `README.md`.

## Repository Structure

```text
sts2-mod-spireadvisor-colab/
├── README.md                               # 简体中文文档 (default)
├── README_EN.md                            # English documentation
├── SKILL.md                                # 6-stage workflow & engineering truthfulness gates
├── references/
│   └── colab_pitfalls_and_fixes.md         # Battle-tested Colab / Kaggle / SpireHost / SpireAdvisor guide
└── scripts/
    ├── inspect_sts2_mod.py                 # Inspect any STS2 mod (.zip/folder): manifest, DLL SHA-256, PCK v2/v3 localization
    ├── colab_live_template.py              # Detailed live win-rate dashboard (6 KPIs, dual win-rate & floor SVG charts, /details link)
    ├── generate_colab_train_nb.py          # Standardized 6-cell Colab training notebook generator (with Cell 5 anti-disconnect note)
    └── render_user_guide_pdf.py            # Cross-platform Edge/Chrome/Chromium A4 Chinese PDF + README.md generator
```

## Installation

### Option 1: Ask Your AI Agent in Natural Language (Easiest)
Copy and paste this sentence directly to your AI coding agent (Antigravity, Claude Code, Codex, Cursor, etc.):

```text
Install the Agent Skill from https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab into my global skills directory.
```

### Option 2: Download Release Zip
Download the latest `sts2-mod-spireadvisor-colab-v*.zip` from [Releases](https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab/releases) and extract it into your agent's global `skills/` directory:
- **Antigravity (Windows)**: `%USERPROFILE%\.gemini\config\skills\`
- **Antigravity (macOS / Linux)**: `~/.gemini/config/skills/`

### Option 3: Git Clone
```bash
git clone https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab.git \
  ~/.gemini/config/skills/sts2-mod-spireadvisor-colab
```

### Other Agent Skills-Compatible Agents
Place the entire `sts2-mod-spireadvisor-colab/` folder into your agent's `skills/` directory so `SKILL.md` sits at the skill root.

## Standalone Script Usage

```bash
# 1. Inspect any STS2 mod (manifest, dependencies, DLL SHA-256, PCK eng/zhs localization)
python scripts/inspect_sts2_mod.py path/to/YourMod.zip --out mod_inspect.json

# 2. Render an A4 Chinese PDF user guide & README.md (auto-detects Edge / Chrome / Chromium)
python scripts/render_user_guide_pdf.py \
  --mod-name "YourModName" \
  --mod-version "1.0.0" \
  --char-id "YOUR_MOD_CHARACTER_ID" \
  --pyz-name "YourMod-Colab.pyz" \
  --train-nb "YourMod_Colab_Train.ipynb" \
  --eval-nb "YourMod_Colab_BlindEval.ipynb" \
  --advisor-zip "SpireAdvisor-YourMod.zip" \
  --out-pdf "YourMod_Training_Guide.pdf"
```

## Key Features
- **Full Content Detection & Adaptation**: Detects and guides adaptation for modded **characters, cards, relics, powers, potions**, as well as custom **events (`events / event_page`), acts/maps (`acts`), and enemies/encounters (`monsters / encounters`)** — covering pool registration, append-only vocab/catalog updates, and localization merging. *(Note: events containing non-standard custom Godot UI minigames or popups may still require minimal Harmony headless shims in `SpireHost` based on observed stack traces.)*
- **Direct Upstream GitHub Sync + Scratch Training Default**: Pulls the latest `YuuLuo/spirenet` directly from GitHub and patches `SpireAdvisor` incrementally. New modded characters **train from scratch (clean random initialization, e.g., 4M or 19M) by default** to avoid vanilla character priors; warm-start from an existing mod checkpoint or optional pinned base mirror ([base-weights-v2.2](https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab/releases/tag/base-weights-v2.2)) is only used when explicitly requested.
- **Standardized Colab Training + Detailed Live Dashboard**: Generates a consistent 6-cell Colab training notebook (`generate_colab_train_nb.py`) with Cell 5 anti-idle-disconnect guidance and an embedded detailed win-rate/floor dashboard (`colab_live_template.py`). Blind evaluation and card pick-rate notebooks default to Google Colab (Kaggle zero-Drive blind-eval notebook is generated on demand when requested).
- **Strict Pure No-SL Policy**: Zero draw-pile peeking and zero save-scumming; includes 500-game blind evaluation (Wilson 95% CI) and card pick-rate ranking workflows.
- **Engineering Truthfulness Gates**: Enforces strict separation of verified facts, code inferences, and unverified hypotheses, plus mandatory archive-vs-source hash verification before delivery.

## Support
If this skill saved you hours of adapting STS2 mods or setting up Colab headless training, please consider giving this repo a **Star** ⭐ on GitHub — it really helps!
