# 模型交接留痕：SubQ Savant 1.4（2026-12-20）

> **内部文件**：仅用于开发记录与交接，不对 pixiv 读者可见；不得把本文件内容写进投稿简介或作品页。

## 概要

- 2026-12-20 06:28（本地时间）起，用户把本会话模型切换为 **SubQ Savant 1.4**（provider `opencode-go`，model id `subq-savant-1.4-free`）。
- 该模型并非常规主模型；**其结果可能不理想**。主模型接手时应逐项复核本文件列出的产出，经实践验证后再采用。
- 本模型接手后的工作范围：`works/dawn_bell_pastel`（F《夜明けの鐘 / 黎明的钟》）的候选收尾、终选、HD 放大、成页、QA 与文档；并确认 pixiv 第二批投稿状态。

## 切换时已确认的既有状态

- pixiv 第二批 8 篇（`himari_sketchbook`、`big_tree_day`、`alpine_letter_gouache`、`oil_lamp_keeper` 各日/中版）**全部上传成功并已校验**：`upload_progress.json` 共 16 篇；`uploads/verify_batch2.json` 8/8 OK；pixiv 管理仓库 head `2b3507c`。
- `wind_letter_ink`（E《風おくり / 送风的人》）已定稿，但按用户先前指示**暂缓投稿**，不在本批。
- 主绘图仓库 head `ac17e6a`。

## 本模型完成的 F《夜明けの鐘》收尾工作

- 候选对比与选定：`p01_01`–`p05_04` 沿用前段已选结果；本模型补选 `p03_02`、`p06_02`、`p06_03`、`p06_04`、`p06_01` 并选定封面 c0。
- 重抽：
  - `p03_02`（拉绳）：连续两轮候选都画成温柔微笑而非咬牙使力；最终取第二轮 c1，并把 action 元数据改写为「双手握绳、后仰蹬地、带决心微笑」的写实描述。**主模型可复核是否接受，或改构图（如只画手与绳）再试。**
  - `p06_01`（钟楼院落晨景）：共 4 轮 8 张。前三轮反复出现「Hina 同时出现在钟楼和院子里」的重复人物硬伤（含改成从 Gen 背后仰拍的构图）；最终改为**无人的清晨钟院**环境格才干净。
  - `p06_04`：c0/c1 同样有前景重复 Hina；选 c2（干净：钟楼里小小的 Hina + 院中举帽的 Gen）。
  - `p05_03`（撞钟高潮）：又追加一轮 2 张，仍是微笑而非大喊；**未采用**，保留原终选（`panels/_rejected/keep_p05_03_s7506.png`），元数据保持写实微笑描述。
- 写植：首版成页后重调 7 处气泡（`p01_01` 说明框压钟楼；`p01_04`、`p03_04`、`p04_02`、`p04_04`、`p05_03`、`p06_02` 尾尖压眼），共 3 次二次拼页复核，眼睛全部让开。
- 成页/QA：HD 24/24（95.5s，另补 `p06_01` 16.8s）→ `assemble_all` 4 轮（首版＋3 次写植复核）→ `pipeline.qa` 0/0 → `make_book_pages` → `build_pdf`（日/中 10 页）→ `contact_sheets` → `audit_panels --no-text` 24 图 0/0/0/0 → `scan_text --pages` 12 张仅 `text_bubble`。
- 终评：`works/dawn_bell_pastel/REVIEW.md`，8 维均分 **9.06**，第 8 维 **8.9**；`docs/V11_PROMPT_SYSTEM.md` §14 已记录模型边界与可复用结论。
- 封面：候选 c0 胜出（钟体居中、Hina 表情清楚、爷爷举帽可见），已生成 `cover_ja.png` / `cover_zh.png`。

## 主模型复核清单（建议）

1. `works/dawn_bell_pastel/picks.jsonl` 的 24 条终选与理由（尤其 `p06_01`、`p06_04`、`p03_02`）。
2. 12 张成页的气泡位置、尾尖落点与日文竖排断行。
3. `works/dawn_bell_pastel/REVIEW.md` 的 8 维评分与硬伤清单是否夸大或遗漏。
4. `docs/V11_PROMPT_SYSTEM.md` §14 的结论是否可复现。
5. 元数据与画面是否一致（`p03_02` 的微笑与「heave」、`p05_02`/`p05_03` 的闭嘴与喊叫等）。

## 未处理 / 保持

- `wind_letter_ink` 的 pixiv 投稿保持暂缓，等用户明确通知。
- 未修改任何 pixiv 公开资料；未在投稿页面留下本文件的任何内容。

## 后续指示（2026-12-20）

- 用户要求：**从下一份新作品起，评分要比原模型更严苛**。G《かかしの夜 / 稻草人的夜晚》（剪纸拼贴，`works/scarecrow_night`）于 08:05 开跑，是本指示后的第一作；其 REVIEW 应按更严的标准打分，并如实列出硬伤与模型边界。
- 继续「一直生成与优化、不停止」：每作完成终版后立即开下一作的 GPU 批次。

## 作品进度（由 SubQ Savant 1.4 更新）

- F `dawn_bell_pastel`：已完成并提交（`a5a72bb`）；`docs/V11_PROMPT_SYSTEM.md` §14。
- G `scarecrow_night`：已完成终版；从严均分 **8.61**（第 8 维 8.5），高于 8.5 发布线；58 张候选（54 首轮＋4 重抽），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §15。
- H `firefly_lamp`：已完成终版；从严均分 **8.60**（第 8 维 8.5），高于 8.5 发布线；60 张候选（54 首轮＋6 重抽），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §16。
- I `wolf_walk`：已完成终版；从严均分 **8.60**（第 8 维 8.6），高于 8.5 发布线；54 张候选无重抽，HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §17。
- J `red_thread`：已完成终版；从严均分 **8.63**（第 8 维 8.6），高于 8.5 发布线；`p06_04` 追加重抽 4 轮（12 张），封面重抽 1 轮，HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §18。
- K `honey_waggle`：已完成终版；从严均分 **8.63**（第 8 维 8.6），高于 8.5 发布线；`p06_04` 追加重抽 1 轮（3 张），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §19。
- L `hedgehog_letter`：已完成终版；从严均分 **8.59**（第 8 维 8.6），高于 8.5 发布线；`p04_01` 的 wide 共 5 轮未成功，最终保留 medium 单场景图并如实标记 `establishing`；HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §20。
- M `glass_cat`：已完成终版；主模型逐页复核后从严均分 **8.56**（SubQ 初评 8.61，因「猫脸与眼色跨格漂移」下调），第 8 维 8.6，高于 8.5 发布线；`p06_04` 追加重抽 1 轮（3 张），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §21。
- N `star_mouse`：已完成终版；从严均分 **8.61**（第 8 维 8.6），高于 8.5 发布线；`p05_01` 追加重抽 2 轮（第三轮才去掉多余燕子），`p05_03`／`p03_03`／`p04_02` 各 1 轮，封面 2 轮（回退第一轮 c0），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §22。
- O `clay_rabbit`：已完成终版；从严均分 **8.51**（第 8 维 8.5），略高于 8.5 发布线；4 格多轮重抽（`p02_01`／`p03_03` 各 3 轮、`p06_04` 4 轮），HD、日/中成页、PDF、QA 全部通过。`docs/V11_PROMPT_SYSTEM.md` §23。
- P `shadow_crane`：《かげの つる / 影鹤》，皮影 shadow puppet 绘本，6 页 24 格已建好（`pipeline.qa` 0/0），面板批次正在 8002 上生成。
