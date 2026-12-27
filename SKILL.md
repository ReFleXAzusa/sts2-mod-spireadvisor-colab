---
name: sts2-mod-spireadvisor-colab
description: >-
  End-to-end workflow to adapt any Slay the Spire 2 (STS2) character mod (.zip or mod folder)
  to the latest SpireAdvisor / SpireNet pulled directly from GitHub (YuuLuo/spirenet),
  build a self-contained Colab headless training package (.pyz + training/eval/pick-rate notebooks)
  and updated Windows SpireAdvisor package, and generate a clear step-by-step Chinese PDF user guide.
  Use whenever the user submits an STS2 mod file and asks to adapt it to SpireAdvisor, train an RL model
  for a modded STS2 character on Colab/Kaggle, or package a modded SpireNet training kit with a PDF guide.
---

# STS2 Mod → SpireAdvisor 自动适配 & Colab 无头训练打包技能

本技能用于将任意《杀戮尖塔 2》（STS2）角色 Mod（`.zip` 或包含 `.json / .dll / .pck` 的目录）自动适配到最新版 **SpireNet / SpireAdvisor**（从 GitHub `https://github.com/YuuLuo/spirenet` 拉取），产出**可在 Google Colab 无头训练的完整运行包**、**适配后的本地 SpireAdvisor 安装包**，以及一份**面向用户的中文 PDF 操作指导书**。

> **铁律**：全流程严格遵守工程真实性原则——区分已验证事实、代码推断与未验证假设；不将本地 CPU/模拟测试包装为真实 Colab GPU 实机测试；不预测未实测的胜率百分比；交付前必须核验归档产物与源码一致。

---

## 执行前必读参考
- 遇到 Colab/Kaggle/STS2 适配细节或踩坑点时，先读 [references/colab_pitfalls_and_fixes.md](references/colab_pitfalls_and_fixes.md)。
- 附带脚本：
  - `scripts/inspect_sts2_mod.py`：解析任意 STS2 Mod（`.zip` 或目录）的清单、依赖、`.pck` 本地化表（英/中）及 `.dll` 类型信息。
  - `scripts/render_user_guide_pdf.py`：根据适配产物信息生成 A4 中文 PDF 操作指导书（调用本机 Edge Headless 渲染）。

---

## 标准 6 阶段工作流

### 阶段 1：检查输入 Mod 与本地环境
1. 确认用户提供的 Mod 路径（`.zip` 或文件夹）及所需前置依赖 Mod（如 `STS2-RitsuLib`），同时定位本机 STS2 游戏目录（默认检查 `D:\Steam\steamapps\common\Slay the Spire 2` 与创意工坊 `D:\Steam\steamapps\workshop\content\2868840`）。
2. 运行解析脚本获取 Mod 结构（不要凭文件名猜测）：
   ```powershell
   python "<skill_dir>/scripts/inspect_sts2_mod.py" "<mod_path>" --out "<work_dir>/mod_inspect.json"
   ```
3. 核对输出：Mod ID、版本号、依赖列表、角色 ID、卡牌/遗物/能力/药水数量，以及是否包含**新事件（`events`）、新地图/新幕（`acts`）、新敌人/遭遇（`monsters / encounters`）**和 `.pck` 英/中本地化条数。若缺少前置依赖 DLL，先向用户确认路径再继续。

### 阶段 2：从 GitHub 拉取最新版 SpireNet / SpireAdvisor
1. 拉取上游仓库（新建独立工作目录，绝不覆盖用户现有已跑出的训练存档）：
   ```powershell
   git clone --depth 1 https://github.com/YuuLuo/spirenet.git "<work_dir>/spirenet_upstream"
   ```
2. 查询 GitHub Latest Release（`https://api.github.com/repos/YuuLuo/spirenet/releases/latest`）获取最新官方发布的 SpireAdvisor 包与基座权重清单，记录实际拉取的 **commit SHA** 与 **Release Tag**。

### 阶段 3：适配 Mod 到 SpireHost（无头宿主）与 SpireAdvisor
详细避坑规则见 [references/colab_pitfalls_and_fixes.md](references/colab_pitfalls_and_fixes.md)，核心步骤：
1. **游戏 DLL 与依赖集成**：将 Mod `.dll` 与前置依赖库放入 `game/`，更新 `game/pools.txt`（注意通过自定义 Attribute 注册的遗物/卡牌，以及 Mod 新增的**事件池、遭遇池、新幕（Act）池、药水池**）。
2. **本地化合并与哈希登记**：从 Mod `.pck`（Godot PCK v2/v3）提取英文全部本地化表（含 `cards / relics / powers / potions / characters / events / acts / encounters / monsters`）并入 `game/fair-localization-eng.json`，计算新 SHA256 并登记到 `SpireHost.Core/Boot/Bootstraps.cs`。
3. **无头兼容性检查（含新事件与新地图）**：仅在真机启动或对局报错时添加最小化 Harmony 隔离补丁（屏蔽 Godot 节点/渲染空指针、或新事件中依赖前台 UI 的特殊弹窗/动画回调），**严禁修改游戏核心规则或引入 SL/偷看抽牌堆**。
4. **词表增量追加（Append-Only）**：保持已有词条 ID 不变，仅在末尾追加新角色、新卡牌、新遗物、新能力、新药水，以及（若 Mod 包含）新 **`event`、`event_page`、`act`、`encounter`、`monster`** 词条；同步更新 Python 侧所有 `vocab_hash` / `catalog_hash` 校验点与 `removal-ratings.json`。
5. **编译与本地真机冒烟验证**：编译 `SpireHost.dll`，用新角色在本地 CPU 至少跑通 **1～2 局完整对局**，确认零启动异常、零协议错误；**若 Mod 包含新事件或新地图（Act）**，需额外确认对局能正常进入并完成新事件选项与新幕地图推进（不出现未知 `event_page` / `act` ID 或未处理交互）。
6. **适配最新版 SpireAdvisor**：
   - 保留上游最新版 `SpireAdvisor` 的 `server/spire/model.py`（切勿用旧版 `model.py` 整文件覆盖，防止丢失 `batch_fast_flags_from_encoded` 等新符号）；
   - 将新词表/目录及（若有）自定义机制模块以增量补丁方式合入 `SpireAdvisor/server/`；
   - 本地调用 `infer.load_model(..., device=torch.device('cpu'))` 实测加载与前向预热通过，并打包为 `WindowsInstall/SpireAdvisor-<ModID>-v<Ver>.zip`。

### 阶段 4：（按需）自定义机制模块与数值单测
- 若 Mod 具有原版模型难以直接理解的特殊机制（如特殊资源区间、模 N 触发计数、因数/特殊公式），可设计**零门控残差模块**（输出层权重严格零初始化）。
- **强制验证门禁**：
  1. 编写多样本填充批次数值单测（`B >= 3, T = 16 / 64 / 128`），绕过零门控直接断言原始特征数值精确无误（确保生物特征用 `dest[cre_idx]`、池化子行用 `rel[:, 0] // T`，非该角色样本严格全 `0.0`）；
  2. 验证第 0 步与原基座输出差异 `max |diff| == 0.0`，第 1 步反传梯度非零。

### 阶段 5：打包 Colab 无头训练与评估套件
1. **构建自包含 Linux x64 `.pyz`**：
   - 内置 `.NET 9` Linux x64 运行时、原生 C 扩展编译脚本、`SpireHost.dll`、Mod DLL 与本地化包；
   - 内置 Colab `/proc/self/cgroup` `LD_PRELOAD` 垫片；
   - 禁用 Colab Python 3.13 会崩溃的 CUDA Graphs（`use_graphs=False, cuda_graphs=False`）；
   - 后台进程使用 `setsid nohup ... < /dev/null &` 防止停止日志时误杀训练；
   - `sync_to_drive()` / `restore_from_drive()` 必须**同时增量同步** `ckpt/latest.pt`、`KROU-SpireNet.pt`（或 `<Mod>-SpireNet.pt`）、`KROU-Best.pt`、`metrics.jsonl`、`evaluations/`、`exit_bank/`、`macro3_gate.json` 与 `macro3_pilot/`；
   - 后台固定 64 局评估单轮预算设为 `round_budget_s = 3600`。
2. **生成 3 个开箱即用笔记本**（放进 `ColabUpload/`）：
   - `<Mod>_Colab_Train.ipynb`：挂载 Drive → 硬件检测 → `--check` 自检 → 后台启动训练 + 内嵌实时可视化胜率面板 → 日志跟踪 → 安全停机同步；
   - `<Mod>_BlindEval.ipynb`（同时提供 Kaggle 零 Drive 版）：全新随机种子 500 局盲测（EMA 贪心、纯单局 No-SL、Wilson 95% 区间、致死 Top 5）；
   - `<Mod>_CardPickRate.ipynb`：中文卡牌抓率全榜（总抓率、首遇抓率、一/二/三幕抓率、复抓率、抓后胜率）。
3. **归档一致性核验（强制）**：逐一读取生成的 `.pyz` 与 `SpireAdvisor.zip` 内部关键文件哈希，确认与源码 100% 一致。

### 阶段 6：生成中文 PDF 指导书与 README.md 并统一交付（强制门禁）
1. **统一交付总目录结构**：将所有面向用户的最终产物汇总到同一个交付目录 `<work_dir>/<ModName>_Delivery/`，避免只打包 `ColabUpload/` 子目录导致遗漏说明书或本地实战包：
   - `<ModName>_使用指南.pdf`（中文 A4 操作指导书，**必选**）
   - `README.md`（中文快速上手说明，**必选**，与 PDF 同步生成）
   - `ColabUpload/`（`.pyz` + 训练/盲测/抓率 `.ipynb`）
   - `WindowsInstall/`（`SpireAdvisor-<ModID>-v<Ver>.zip`）
2. 调用脚本同时生成中文 PDF 指导书与配套 `README.md`（脚本会自动探测 Windows/macOS/Linux 的 Edge / Chrome / Chromium）：
   ```powershell
   python "<skill_dir>/scripts/render_user_guide_pdf.py" `
     --mod-name "<Mod中文/英文名>" `
     --mod-version "<版本号>" `
     --char-id "<角色ID>" `
     --spirenet-ref "<GitHub commit/tag>" `
     --pyz-name "<pyz文件名>" `
     --train-nb "<训练ipynb文件名>" `
     --eval-nb "<盲测ipynb文件名>" `
     --advisor-zip "<SpireAdvisor zip文件名>" `
     --out-pdf "<work_dir>/<ModName>_Delivery/<ModName>_使用指南.pdf" `
     --out-readme "<work_dir>/<ModName>_Delivery/README.md"
   ```
3. **强制交付核验（严禁跳过阶段 6）**：
   - 交付前必须实际检查 `<ModName>_使用指南.pdf` 存在且文件大小 `> 0`（以 `%PDF-` 开头），以及 `README.md` 存在且非空；
   - 若目标环境确实没有安装 Edge/Chrome/Chromium 导致 PDF 渲染失败，脚本会先落盘 `README.md` 与可打印 `.html` 并返回非零退出码——此时**严禁静默跳过或假装完成**，必须向用户明确报告缺少 Headless 浏览器并给出 `.html` 打印为 PDF 的说明。
4. 向用户交付时，提供所有产物可点击链接，并按工程真实性原则明确列出：
   - **已验证项**（注明 GitHub 版本、Mod 版本、本地硬件、样本量与实测结果）；
   - **待用户云端实测项**（Colab L4 实机训练稳定性、500 局盲测真实胜率）。
