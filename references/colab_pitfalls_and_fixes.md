# STS2 Mod 适配 SpireAdvisor / Colab 实战避坑手册

本参考汇总了在真实 Google Colab（L4 / T4）、Kaggle（T4 x2）与 Windows SpireAdvisor 上经过实测验证的关键坑点与修复方案。

## 1. Colab Linux 容器必踩坑点（必须内置进 `.pyz`）

1. **`.NET 9` CoreCLR `SIGSEGV`（`/proc/self/cgroup` 含 `..`）**
   - 现象：Colab 容器的 `/proc/self/cgroup` 为 `0::/../../jupyter-children`，导致 `.NET 9` 初始化时直接段错误退出（`returncode=3`）。
   - 解法：启动前检测 `/proc/self/cgroup` 是否含 `..`，自动用 `gcc -shared -fPIC` 编译 `fix_cgroup.so`（拦截 `fopen/fopen64/open/open64` 重定向到 `/tmp/clean_cgroup`，内容 `0::/\n`），并将 `LD_PRELOAD` 写入 `configs/*.toml`。
2. **Colab Python 3.13 + PyTorch CUDA Graphs 崩溃**
   - 现象：`libtorch_cuda.so` 在开启 CUDA Graphs 时直接崩溃。
   - 解法：`colab_setup.py` 与 `exit_teacher.py` 中统一强制 `use_graphs=False, cuda_graphs=False`。
3. **`nohup` 被停止 `tail -f` 误杀**
   - 现象：用户停止 Cell 5 的 `tail -f` 时，同进程组的训练进程收到 `SIGINT` 退出。
   - 解法：Cell 4 必须使用 `setsid nohup python -u ... >> log 2>&1 < /dev/null &`。
4. **L4（22 GB VRAM, 12 vCPU, BF16）最优并发参数**
   - `actors=2, envs_per_actor=14`（`q_a = 0.4` 精确整数比；注意 `actors=3` 会触发浮点精度 `0.6000000000000001 > 0.6` 断言失败）；
   - `micro_batch=256, micro_tokens=49152`；
   - 绝对瓶颈在 **12 vCPU 跑 `.NET` 模拟器**，不是 GPU 显存。
5. **Drive 增量同步与断点恢复（防掉线丢 ExIt / Macro 进度）**
   - `sync_to_drive()` 与 `restore_from_drive()` 必须覆盖：
     - `ckpt/latest.pt`、导出推理权重、历史最佳权重、`best_eval.json`、`metrics.jsonl`、`train_state.json`、`macro3_gate.json`；
     - 增量目录：`evaluations/*/*.json`、`exit_bank/*`、`macro3_pilot/*.json`；
   - 同一台未回收虚拟机覆盖新 `.pyz` 时，需删除 `WORK_DIR/.unpacked_*` 标记才能触发重新解压。
6. **固定 64 局评估预算**
   - `eval_envs=2` 时若 `round_budget_s=2400`（40 分钟），强模型长局易在 58/64 局超时变成 `partial` 导致漏存 Best 权重；建议设为 `round_budget_s=3600`。

## 2. SpireNet 张量坐标系约定（编写自定义机制模块必读）

- **顶层实体 Token（`SEAT / CREATURE / CARD / RELIC`）**：`dest < B * T`，所属样本 = `dest // T`，目标槽位 = `dest[raw_idx]`。读取按目标槽位聚合的张量（如能力/层数）时，**必须**用 `dest[cre_idx]`，严禁混用原始行索引 `cre_idx`！
- **池化子行（`Ent.POWER` 当 `pool_children=True` 时）**：`dest >= B * T`，所属父节点槽位 = `rel[:, 0]`，所属样本 = `(rel[:, 0] // T).clamp(0, B - 1)`，严禁用 `dest // T`。
- **动作行（`Ent.ACTION` `Verb.PLAY_CARD`）**：源卡牌槽位 = `rel[:, 0]`，目标生物槽位 = `rel[:, 1]`，牌面实算伤害/段数在 `Ent.VAR`（`rel[:, 0]` 指向源卡牌槽位）。

## 3. SpireAdvisor Windows 端适配要点

- 上游最新版 `SpireAdvisor`（如 v1.9.0+）的 `server/spire/model.py` 包含 `batch_fast_flags_from_encoded` 等推理专用符号，**严禁直接用旧版训练仓的 `model.py` 整文件覆盖**，必须基于上游最新版 `model.py` 做增量注入。
- `server/infer.py` 的 `load_state_dict` 需兼容新旧可选零门控子模块，避免旧权重无法加载。
- 适配完成后必须用本机 `.spireadvisor\venv\Scripts\python.exe` 实测调用 `infer.load_model(ckpt, device=torch.device('cpu'))` 确认加载与前向预热均无报错。

## 4. Godot PCK v3 解包要点（提取 Mod 本地化）

- STS2 Mod 的 `.pck` 多为 Godot PCK v3（`magic=b'GDPC', ver=3, flags=2`）：
  - Offset 24: `file_base` (`uint64`)
  - Offset 32: `dir_offset` (`uint64`)
  - 跳转至 `dir_offset`，读取 `n_files` (`uint32`)，每条记录为 `path_len (u32) + path + ofs (u64) + size (u64) + md5 (16B) + flags (4B)`，文件实际偏移为 `file_base + ofs`。

## 5. 大型内容 Mod：新事件 / 新地图（Act）/ 新遭遇适配清单

当 `inspect_sts2_mod.py` 检测到 `has_custom_content` 中 `events / acts / encounters / monsters / potions` 为 `true` 时，必须按以下清单逐项核对：

1. **词表（`vocab.json` & `catalog.json`）append-only 追加**：
   - 新事件：`event`（事件 ID）+ `event_page`（事件所有页面 key，否则打开事件页会报未知 `EVENT_PAGE_KEY`）；
   - 新地图/新幕：`act`（新 Act ID）+ `encounter`（所有小怪/精英/Boss 遭遇 ID）+ `monster`（怪物模型 ID）；
   - 新药水：`potion`。
2. **`game/pools.txt` 注册**：
   - 将新事件、新遭遇、新 Act 与新药水按 `SpireHost` 池格式登记，确保无头开局和地图生成能抽到新内容。
3. **本地化合并**：
   - 将 `.pck` 中的 `events.json`、`acts.json`、`encounters.json`、`monsters.json`、`potions.json` 英文表一并合并进 `game/fair-localization-eng.json` 并刷新 `Bootstraps.cs` SHA-256。
4. **无头交互边界**：
   - 普通多选事件选项（`Kind.EVENT`）与标准选牌事件（`Kind.CARD_SELECT`）由 `SpireHost` 原生支持；
   - 若新事件包含**自定义非标准 Godot UI 小游戏或特殊异步弹窗**，需在 `SpireHost.Core/Boot/` 中按实测调用栈补充最小化 Harmony 无头适配补丁（不得跳过正常收益/代价或破坏规则）。

