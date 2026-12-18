# manga-forge

> オリジナル全彩漫画を、一コマずつ丁寧に仕上げる制作プロジェクト。
>
> 原创全彩漫画制作项目：从故事、分镜到成页与 PDF，一格格把“AI 插画拼贴”做成真正能读的漫画。

[![License: AGPL v3](https://img.shields.io/badge/License-AGPLv3-blue.svg)](LICENSE)

## 关于这个项目

`manga-forge` 是一套“人类漫画制作流程 + 本地图像生成 + 程序化拼页写植”的完整流水线。核心信条是：

**AI 只画单格画面；故事、文字ネーム、分镜、拼页、气泡写植与 QA 由可检查、可复现的流程控制。**

不整页生成漫画，不让图像模型在画面里写字，不用固定网格和立绘复用来冒充漫画。每一格独立生成、至少两张候选对比淘汰，终选面板再经过 HD 放大、程序拼页、日/中双语写植与逐页人工复核。

## 作品（v10 · 4 部全新全彩，四格仅 1 篇）

| 作品 | 类型 | 规格 | 终版评审 |
|---|---|---|---:|
| [《真夏の幽霊さん / 盛夏的幽灵同学》](works/yonkoma_summer/REVIEW.md) | 四格（唯一四格） | 4 页 / 32 格 / 59 气泡 | **9.04** |
| [《空を縫う放課後 / 放学后缝补天空》](works/oneshot_sky/REVIEW.md) | 短篇 | 14 页 / 64 格 / 70 气泡 | **9.09** |
| [《明日のわたしへ / 给明天的我》](works/serial_phone/REVIEW.md) | 连载第 1 话 | 14 页 / 65 格 / 69 气泡 | **9.03** |
| [《地獄の面接、はじめます / 地狱面试，现在开始》](works/oneshot_hell/REVIEW.md) | 短篇 | 10 页 / 46 格 / 47 气泡 | **9.01** |

- 全部为原创全彩作品，共 **42 页 / 207 格**；每部作品均提供日文竖排版与简体中文横排版。
- 每作 `REVIEW.md` 记录 7 维评分（按 [`docs/RUBRIC.md`](docs/RUBRIC.md)）、硬伤清单、已知小瑕疵、返工记录与资产清单。
- 成页、HD 面板、候选、PDF 等大图按 large-art 策略保留在本地磁盘，不进入仓库；仓库保存流水线代码、剧本与分镜 JSON、提示词资产、选稿理由与评审记录。
- v9.3 的三作基线已归档至 `works/_baseline_v93/`。

## 制作流程

| 阶段 | 负责 | 产物 |
|---|---|---|
| 企画 / 起承转合 / 台词 | 文字创作 | `work.json`、`cast.json`、`name.json` |
| 角色与场景锚点 | Krea2 文生图 + 目检筛选 | `refs/*.png` |
| 单格作画 | Krea2 Turbo（质量分档 + 候选对比） | `panels/*.png`、`picks.jsonl` |
| 筛选与局部修复 | 人工审图 + MOSS-Image-Edit | `panels/_rejected/`、修复记录 |
| 拼页 / 气泡 / 竖横排写植 | 程序（PIL） | `pages/p01.png`、`p01_zh.png` … |
| HD 2× 放大 | RealESRGAN_x4plus_anime_6B | `panels_hd/*.png` |
| 封面 / 书籍页 / PDF | Krea2 + 程序叠字 | `covers/`、`book/`、`out/*.pdf` |
| 规则与质量审计 | 程序 + 逐页复核 | `pipeline.qa`、`audit_panels`、`qa/` |

### v10 流水线能力

- **16 套新版式**：主格出血、斜切格、竖列、默页、行动页等；按页情绪选择版式，而非固定网格。
- **写植系统**：日语竖排（标点旋转/小假名/数字直排）与中文横排；`speech / shout / thought / whisper / narration / small / box / digital / shaky / anger` 等气泡类型；逐气泡 `pos / tail / font_size / size / avoid` 控制。
- **生成质量分档**：普通格 0.54MP / 8 步 / 2 候选；Hero 格 0.78MP / 9 步 / 3 候选；small 格 0.42MP / 7 步 / 2 候选。面板占比 `>= 0.42` 自动升为 Hero，也可显式指定 `quality: "hero"`。
- **关键修复**：`no_bubble_hint` 关闭导致模型烘焙空白气球的构图提示；`expected_people`、锁人数措辞、参考图与 `appearance_override` 控制同格人物数与外观；MOSS 局部修复去多余人物/改道具。
- **QA 工具链**：`scan_text.py`、`audit_panels.py`、`char_consistency.py`、`page_metrics.py`、`page_sheet.py`、`pick.py --note`、`repair.py`、`ab_test.py`、`contact_sheets.py`、`grid_panels.py`、`bubble_geom.py`。
- **成书**：`make_book_pages.py`、`build_pdf.py`（封面 → 扉页 → 正文 → 版权页 → 后记，日/中双语）、`upscale_batch.py`、`assemble_all.py`。

## 仓库结构

```text
manga-forge/
├─ pipeline/                 生成、拼页、写植、版式、特效、QA 核心模块
├─ tools/                    选稿、联系表、HD 放大、PDF、MOSS 修复、审计工具
├─ skill/manga-forge/        可复用 Skill（v10）
├─ docs/                     方法论、评分表、v10 进度、迭代日志、A/B 与流水线文档
├─ works/
│  ├─ yonkoma_summer/        四格《盛夏的幽灵同学》（唯一四格）
│  ├─ oneshot_sky/           短篇《放学后缝补天空》
│  ├─ serial_phone/          连载第 1 话《给明天的我》
│  ├─ oneshot_hell/          短篇《地狱面试，现在开始》
│  └─ _baseline_v93/         v9.3 三作基线归档
├─ RESUME.md                 终版交接与复现命令
└─ LICENSE                   GNU AGPL v3.0
```

每部作品目录：

```text
works/<work>/
  work.json                 风格、标题、后记、封面提示词与参数
  cast.json                 角色 appearance / 设定图 prompt / 场景
  name.json                 文字ネーム：页 → 版式；格 → 镜头/动作/背景/情绪/气泡
  picks.jsonl               每格候选选择记录与理由
  REVIEW.md                 7 维评审、硬伤、小瑕疵、返工与资产清单
  panels/                   终选面板 + candidates/ + _rejected/（本地）
  panels_hd/                HD 2× 面板（本地）
  pages/                    日/中成页 p01.png / p01_zh.png …（本地）
  covers/                   封面候选与叠字成品（本地）
  book/ covers/ qa/ out/    书籍页、联系表、PDF（本地）
```

## 快速开始

```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
cd F:\TEMP\anime\manga-forge

# 1) 校验文字ネーム（不耗 GPU）
& $py -X utf8 -m pipeline.qa --work works\serial_phone

# 2) 启动本地 ComfyUI（不跑图时请关闭；勿关闭用户其他应用）
& "C:\NEED_FOR_SYSTEM_CHR\.venv\Scripts\python.exe" F:\TEMP\anime\ComfyUI-MOSS\main.py --listen 127.0.0.1 --port 8001 --fp16-vae

# 3) 生成分镜候选（示例）
& $py -X utf8 -m pipeline.generate --work works\serial_phone --stage panels --pages 1

# 4) 对比候选并选稿
& $py -X utf8 tools\page_sheet.py --work serial_phone --page 1 --out D:\temp\sp_p1_sheet.jpg
& $py -X utf8 tools\pick.py --work works\serial_phone --id p01_01 --candidate 0 --note "理由"

# 5) 拼页与日/中写植
& $py -X utf8 -m pipeline.assemble --work works\serial_phone --edition both --pages 1

# 6) HD 放大、重拼成页、PDF
& $py -X utf8 tools\upscale_batch.py --works serial_phone --force
& $py -X utf8 tools\assemble_all.py --works serial_phone --edition both --workers 4
& $py -X utf8 tools\build_pdf.py --work works\serial_phone
```

> 路径与环境可按本机调整；更完整的命令、故障诊断与复现说明见 [`RESUME.md`](RESUME.md)、[`docs/V10_PROGRESS.md`](docs/V10_PROGRESS.md) 与 [`skill/manga-forge/SKILL.md`](skill/manga-forge/SKILL.md)。

## 文档导航

- [`docs/RUBRIC.md`](docs/RUBRIC.md)：7 维评分口径与发布门槛
- [`docs/CRAFT_BENCHMARK.md`](docs/CRAFT_BENCHMARK.md)：人类漫画课程与经典参考对标
- [`docs/V10_PIPELINE.md`](docs/V10_PIPELINE.md)：v10 流水线设计
- [`docs/V10_AB_TESTS.md`](docs/V10_AB_TESTS.md)：画质/耗时 A/B 与 MOSS 修复验证
- [`docs/V10_PROGRESS.md`](docs/V10_PROGRESS.md)：v10 终版台账与复现命令
- [`docs/ITERATION_LOG.md`](docs/ITERATION_LOG.md)：迭代过程、事故与修复记录
- [`RESUME.md`](RESUME.md)：终版交接摘要

## 许可与版权

- 本项目（代码、文档、剧本与原创作品）除另有说明外，均以 **GNU Affero General Public License v3.0（AGPL-3.0）** 发布，详见 [`LICENSE`](LICENSE)。
- 第三方模型权重、LoRA 与工具不随本仓库分发，遵循各自模型卡与许可；本仓库不包含任何第三方参考漫画原页。
- 作品角色与故事均为原创；如引用或再分发本项目内容，请遵守 AGPL-3.0 并保留出处与许可声明。
