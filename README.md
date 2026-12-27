# sts2-mod-spireadvisor-colab

**简体中文** | [English](README_EN.md)

一个面向 **《杀戮尖塔 2》（Slay the Spire 2 / STS2）** 角色与内容 Mod 的 Agent Skill：提交任意 STS2 Mod（`.zip` 或文件夹），引导 AI 代理自动从 GitHub 拉取最新版 [SpireNet / SpireAdvisor](https://github.com/YuuLuo/spirenet) 进行适配，构建可在 Google Colab（及可选 Kaggle）运行的无头强化学习训练与盲测套件（`.pyz` + `.ipynb`）、更新 Windows 本地 `SpireAdvisor` 安装包，并自动生成中文 A4 PDF 操作指导书与配套 `README.md`。

## 目录结构

```text
sts2-mod-spireadvisor-colab/
├── README.md                               # 简体中文文档（默认）
├── README_EN.md                            # English documentation
├── SKILL.md                                # 6 阶段标准工作流与工程真实性门禁
├── references/
│   └── colab_pitfalls_and_fixes.md         # Colab / Kaggle / SpireHost / SpireAdvisor 实战避坑手册
└── scripts/
    ├── inspect_sts2_mod.py                 # 解析任意 STS2 Mod (.zip/目录) 清单、DLL 哈希与 PCK v2/v3 本地化
    ├── colab_live_template.py              # 标准详细版实时可视化胜率面板（6 KPI 卡片 + 胜率/楼层双曲线 + 原生详细报告入口）
    ├── generate_colab_train_nb.py          # 标准 6 格 Colab 训练笔记本生成器（含第 5 格防 Colab 掉线说明）
    └── render_user_guide_pdf.py            # 跨平台自动探测 Edge/Chrome/Chromium 生成 A4 中文 PDF 与配套 README.md
```

## 安装方式

### 方式一：用自然语言让 AI 代理自动安装（最省事）
直接把下面这句话发给你的 AI 代理（Antigravity / Claude Code / Codex / Cursor 等）：

```text
帮我把这个 GitHub 仓库的 Agent Skill 安装到全局技能目录：https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab
```

### 方式二：从 Releases 直接下载压缩包
在 [Releases](https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab/releases) 下载最新 `sts2-mod-spireadvisor-colab-v*.zip`，解压到全局技能目录即可：
- **Antigravity (Windows)**：`%USERPROFILE%\.gemini\config\skills\`
- **Antigravity (macOS / Linux)**：`~/.gemini/config/skills/`

### 方式三：Git 克隆
```bash
git clone https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab.git \
  ~/.gemini/config/skills/sts2-mod-spireadvisor-colab
```

### 其他支持 Agent Skills 规范的代理
将整个 `sts2-mod-spireadvisor-colab/` 文件夹放入对应代理的 `skills/` 目录（确保 `SKILL.md` 位于技能根目录）。

## 辅助脚本独立用法

```bash
# 1. 解析任意 STS2 Mod 结构（清单、依赖、DLL SHA-256、PCK 英/中本地化）
python scripts/inspect_sts2_mod.py path/to/YourMod.zip --out mod_inspect.json

# 2. 生成 A4 中文 PDF 用户操作指导书与配套 README.md（自动探测 Edge / Chrome / Chromium）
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

## 核心特性
- **全内容检测与适配支持**：支持检测并适配 Mod 新增的**角色、卡牌、遗物、能力、药水**，以及**新事件（`events / event_page`）、新地图/新幕（`acts`）与新敌人/遭遇（`monsters / encounters`）**的词表追加、池注册与本地化合并。（注：若 Mod 事件包含非常规自定义 Godot UI 小游戏或特殊弹窗，仍需在无头宿主 `SpireHost` 中按实测报错补充最小化 Harmony 兼容补丁。）
- **上游同步 + 默认纯白板从零训练**：从 `https://github.com/YuuLuo/spirenet` 拉取最新版 SpireNet / SpireAdvisor 做增量适配。新 Mod 角色**默认采用纯白板从零开始训练（如 4M 或 19M）**，不强制引入原版角色先验偏好；仅在迁移旧版 Mod 权重或显式要求热启动时才可选使用初始权重（本仓库保留可选基座镜像 [base-weights-v2.2](https://github.com/ReFleXAzusa/sts2-mod-spireadvisor-colab/releases/tag/base-weights-v2.2)）。
- **统一 6 格 Colab 训练模板 + 详细实时胜率面板**：内置 `generate_colab_train_nb.py` 与 `colab_live_template.py`，统一产出 6 格 Colab 训练笔记本（明确说明第 5 格用于防 Colab 90 分钟空闲掉线）与详细双曲线胜率/楼层面板；盲测与抓率分析默认全部提供 **Colab 版本**，仅在明确要求 Kaggle 时按需生成 Kaggle 版盲测笔记本。
- **纯单局 No-SL 规范**：严格不偷看抽牌堆、不 SL，提供 500 局盲测（Wilson 95% 区间）与卡牌抓率排行规范。
- **工程真实性门禁**：要求严格区分已验证事实、代码推断与未验证假设，交付前强制核验归档产物与源码一致。

## 支持一下
如果这个 Skill 帮你省下了大量适配 STS2 Mod 或折腾 Colab 无头训练的时间，欢迎在右上角点个 **Star ⭐** 支持一下，感谢！
