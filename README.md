# manga-forge

> オリジナル全彩漫画を、一コマずつ丁寧に仕上げる制作プロジェクト。
>
> 原创全彩漫画制作项目：从故事、分镜到成页与 PDF，一格格把“AI 插画拼贴”做成真正能读的漫画。

[![License: AGPL v3](https://img.shields.io/badge/License-AGPLv3-blue.svg)](LICENSE)

**当前状态（2026-12-22）：流水线 v11；共 30 部原创全彩作品（v11 26 部 + v10 4 部），216 页 / 947 格；全部作品日/中双语成页并已发布于 pixiv（60 帖 / 27 个系列）。**

## 关于这个项目

`manga-forge` 是一套“人类漫画制作流程 + 本地图像生成 + 程序化拼页写植”的完整流水线。核心信条是：

**AI 只画单格画面；故事、文字ネーム、分镜、拼页、气泡写植与 QA 由可检查、可复现的流程控制。**

不整页生成漫画，不让图像模型在画面里写字，不用固定网格和立绘复用来冒充漫画。每一格独立生成、至少两张候选对比淘汰，终选面板再经过 HD 放大、程序拼页、日/中双语写植与逐页人工复核。

## v11 相对于 v10 的变化

- **自然语言提示词编译器**（`prompt_version: "v11"`）：不再拼关键词，而是由 `work.json` / `cast.json` / `name.json` 编译成自然语言场景描述；角色外观、道具归属（`appearance_override`）与场景锚点统一注入。
- **非动画媒材扩展**：同一套流程可直接产出水彩、水粉、油画、版画、挂毯、拼贴、马赛克、玻璃、泥金手抄本等 24 种非动画媒材绘本，媒材不飘、不掺 3D/照片质感。
- **物种感知人数护栏**：`species` + `expected_people` 编译为「恰好一只寄居蟹」「一人一狗」等锁人数语句，并配合负向词防止背景人群与同格重复角色。
- **第 8 维评分「画面动感与镜头承接」**：写入 [`docs/RUBRIC.md`](docs/RUBRIC.md)，8 维均分 ≥ 8.5 为发布线，从严打分。
- **对象级教程**：[`docs/V11_PROMPT_SYSTEM.md`](docs/V11_PROMPT_SYSTEM.md) 按 32 节记录每部实产的媒材、返修、气泡调位、模型边界与可复用结论。
- **写植与门禁**：成页后 100% 放大逐格核对日/中两版；`pipeline.qa` 0/0、`audit_panels --no-text` 0/0/0/0、`scan_text --pages` 仅 `text_bubble`、HD 2× 24/24 为止。

## 作品一览

### v11（26 部 · 174 页 / 740 格）

| 作品 | 媒材 | 规格（页 / 格 / 气泡） | 均分（8 维） |
|---|---|---:|---:|
| [《ひまわりの余白 / 向日葵的留白》](works/himari_sketchbook/REVIEW.md) | 表现力数码绘画 expressive digital painting | 8 / 32 / 36 | **8.98** |
| [《おおきな木のした / 大树下面》](works/big_tree_day/REVIEW.md) | 温暖童趣厚涂／点彩绘本 stippled painterly storybook | 8 / 32 / 32 | **9.04** |
| [《明日のわたしへ / 给明天的我》第 2 话](works/serial_phone_ch2/REVIEW.md) | 现代雨夜动画漫画（v11 首个应用） | 14 / 63 / 74 | **8.91** |
| [《明日のわたしへ / 给明天的我》第 3 话](works/serial_phone_ch3/REVIEW.md) | 现代雨夜动画漫画 | 8 / 37 / 46 | **8.97** |
| [《風おくり / 送风的人》](works/wind_letter_ink/REVIEW.md) | 墨线＋透明水彩绘本 ink-and-watercolor | 6 / 24 / 24 | **9.15** |
| [《夜明けの鐘 / 黎明的钟》](works/dawn_bell_pastel/REVIEW.md) | 粉笔粉彩＋彩色铅笔 chalk pastel & colored pencil | 6 / 24 / 24 | **9.06** |
| [《最後の灯 / 最后一盏灯》](works/oil_lamp_keeper/REVIEW.md) | 明暗对照法古典油画 chiaroscuro oil | 6 / 24 / 24 | **8.99** |
| [《雪の峠の郵便屋さん / 雪岭上的邮差》](works/alpine_letter_gouache/REVIEW.md) | 不透明水粉 gouache | 8 / 32 / 33 | **9.00** |
| [《かかしの夜 / 稻草人的夜晚》](works/scarecrow_night/REVIEW.md) | 手撕剪纸拼贴绘本 hand-cut paper collage | 6 / 24 / 24 | **8.61** |
| [《ほたるの あかり / 萤火虫的灯》](works/firefly_lamp/REVIEW.md) | 蜡染布面绘本 hand-dyed batik | 6 / 24 / 24 | **8.60** |
| [《おおかみの さんぽ / 狼的散步》](works/wolf_walk/REVIEW.md) | 木刻版画绘本 linocut print | 6 / 24 / 24 | **8.60** |
| [《あかい いと / 红线》](works/red_thread/REVIEW.md) | 刺绣布面绘本 hand-embroidered felt appliqué on linen | 6 / 24 / 24 | **8.63** |
| [《はちの おどり / 蜜蜂的舞》](works/honey_waggle/REVIEW.md) | 衍纸纸艺绘本 quilled paper filigree | 6 / 24 / 24 | **8.63** |
| [《かぜの てがみ / 风的信》](works/hedgehog_letter/REVIEW.md) | 羊毛针毡绘本 needle-felted wool | 6 / 24 / 24 | **8.59** |
| [《あおい かけら / 蓝色的碎片》](works/glass_cat/REVIEW.md) | 彩绘玻璃绘本 stained glass | 6 / 24 / 24 | **8.56** |
| [《ほしを ひろう / 捡星星》](works/star_mouse/REVIEW.md) | 中世纪泥金手抄本绘本 illuminated manuscript | 6 / 24 / 24 | **8.61** |
| [《きんいろの きず / 金色的裂痕》](works/clay_rabbit/REVIEW.md) | 彩绘陶土浮雕绘本 painted terracotta relief | 6 / 24 / 24 | **8.51** |
| [《かげの つる / 影鹤》](works/shadow_crane/REVIEW.md) | 透光皮影／剪纸影戏 backlit shadow-puppet theatre | 6 / 24 / 24 | **8.66** |
| [《くじらの しっぽ / 鲸的尾巴》](works/mosaic_whale/REVIEW.md) | 马赛克镶嵌壁画绘本 mosaic / opus tessellatum | 6 / 24 / 24 | **8.60** |
| [《すなの うた / 沙之歌》](works/sand_camel/REVIEW.md) | 复古墨线彩色石版画 vintage ink-line color lithograph | 6 / 24 / 24 | **8.69** |
| [《しちほうの こい / 七宝鲤》](works/enamel_koi/REVIEW.md) | 新版画套色木版画 shin-hanga woodblock | 6 / 24 / 24 | **8.64** |
| [《真夏の幽霊さん 第2巻 / 盛夏的幽灵同学 第2卷》](works/yonkoma_summer_v2/REVIEW.md) | 奶油纸底限定色平涂现代四格 | 8 / 16 条 64 格 / 128 | **8.83** |
| [《はぐれぐも / 迷路的云》](works/stray_cloud/REVIEW.md) | 中世纪金底蛋彩木板画 medieval gold-ground egg-tempera | 6 / 24 / 24 | **8.66** |
| [《はるの たね / 春之种》](works/spring_seed/REVIEW.md) | 新艺术植物纹样水粉 Art Nouveau botanical gouache | 6 / 24 / 24 | **8.70** |
| [《ろばの うた / 驴子的歌》](works/donkey_song/REVIEW.md) | 手织奥布松千花羊毛挂毯 Aubusson millefleurs tapestry | 6 / 24 / 24 | **8.70** |
| [《ぴったりの いえ / 刚刚好的家》](works/shell_swap/REVIEW.md) | 手撕彩纸拼贴绘本 painted torn-paper collage | 6 / 24 / 24 | **8.61** |

### v10（4 部 · 42 页 / 207 格）

| 作品 | 类型 | 规格 | 终版评审 |
|---|---|---:|---:|
| [《真夏の幽霊さん / 盛夏的幽灵同学》](works/yonkoma_summer/REVIEW.md) | 四格 | 4 页 / 32 格 / 59 气泡 | **9.04** |
| [《空を縫う放課後 / 放学后缝补天空》](works/oneshot_sky/REVIEW.md) | 短篇 | 14 页 / 64 格 / 70 气泡 | **9.09** |
| [《明日のわたしへ / 给明天的我》](works/serial_phone/REVIEW.md) | 连载第 1 话 | 14 页 / 65 格 / 69 气泡 | **9.03** |
| [《地獄の面接、はじめます / 地狱面试，现在开始》](works/oneshot_hell/REVIEW.md) | 短篇 | 10 页 / 46 格 / 47 气泡 | **9.01** |

- 每作 `REVIEW.md` 记录 8 维评分（按 [`docs/RUBRIC.md`](docs/RUBRIC.md)）、硬伤清单、已知小瑕疵、返工与调位记录及资产清单。
- 每部作品均提供日文竖排版与简体中文横排版；封面、扉页、版权页、后记与 PDF 齐备。
- 成页、HD 面板、候选、PDF 等大图按 large-art 策略保留在本地磁盘，不进入仓库；仓库保存流水线代码、剧本与分镜 JSON、提示词资产、选稿理由与评审记录。
- v9.3 的三作基线已归档至 `works/_baseline_v93/`。

## 制作流程

| 阶段 | 负责 | 产物 |
|---|---|---|
| 企画 / 起承转合 / 台词 | 文字创作 | `work.json`、`cast.json`、`name.json` |
| 角色与场景锚点 | Krea2 文生图 + 目检筛选 | `refs/*.png` |
| 单格作画 | Krea2 Turbo（v11 自然语言提示词 + 质量分档 + 候选对比） | `panels/*.png`、`picks.jsonl` |
| 筛选与局部修复 | 人工审图 + MOSS-Image-Edit | `panels/_rejected/`、修复记录 |
| 拼页 / 气泡 / 竖横排写植 | 程序（PIL） | `pages/p01.png`、`p01_zh.png` … |
| HD 2× 放大 | RealESRGAN_x4plus_anime_6B | `panels_hd/*.png` |
| 封面 / 书籍页 / PDF | Krea2 + 程序叠字 | `covers/`、`book/`、`out/*.pdf` |
| 规则与质量审计 | 程序 + 逐页复核 | `pipeline.qa`、`audit_panels`、`scan_text`、`page_metrics`、`qa/` |

### 流水线能力

- **v11 自然语言提示词编译器**：`prompt_version: "v11"`；按 `species` / `expected_people` 编译锁人数护栏；`appearance_override` 固定换装／换道具后的归属；`no_bubble_hint` 关闭模型烘焙空白气球。
- **24 种非动画媒材**：从数码绘画、水彩、水粉、油画、粉彩到木版、石版、挂毯、拼贴、蜡染、针毡、衍纸、彩玻、马赛克、皮影、陶土、泥金手抄本等，统一以自然语言描述材质与笔触。
- **16 套版式**：主格出血、斜切格、竖列、默页、行动页等；`t4_bleed_hero` / `t4_big_left_3` / `t4_big_right_3` 等模板按页情绪轮换，4 格/页受 QA `max/mean ≥ 1.45` 约束。
- **写植系统**：日语竖排（标点旋转/小假名/数字直排）与中文横排；`speech / shout / thought / whisper / narration / small / box / digital / shaky / anger` 等气泡类型；逐气泡 `pos / tail / font_size / size / avoid` 控制。
- **生成质量分档**：普通格 0.54MP / 8 步 / 2 候选；Hero 格 0.78MP / 9 步 / 3 候选；small 格 0.42MP / 7 步 / 2 候选。面板占比 `>= 0.42` 自动升为 Hero，也可显式指定 `quality: "hero"`。
- **QA 工具链**：`scan_text.py`、`audit_panels.py`、`char_consistency.py`、`page_metrics.py`、`page_sheet.py`、`pick.py --note`、`repair.py`、`ab_test.py`、`contact_sheets.py`、`grid_panels.py`、`bubble_geom.py`。
- **成书**：`make_book_pages.py`、`build_pdf.py`（封面 → 扉页 → 正文 → 版权页 → 后记，日/中双语）、`upscale_batch.py`、`assemble_all.py`。
- **运行约束**：6 GB 显存环境下每进程 ≤ 5–7 张、`panel_batch: 3`、每个 job 后重启 ComfyUI；4 格/页与竖幅大格走非均匀版式。

## 仓库结构

```text
manga-forge/
├─ pipeline/                 生成、拼页、写植、版式、特效、QA 核心模块（v11）
├─ tools/                    选稿、联系表、HD 放大、PDF、MOSS 修复、审计工具
├─ skill/manga-forge/        可复用 Skill（v10，v11 结论见 docs/V11_PROMPT_SYSTEM.md）
├─ docs/                     方法论、评分表、v10/v11 进度、迭代日志、提示词系统文档
├─ works/                    30 部作品（v11 26 + v10 4）+ _baseline_v93/ 归档
├─ RESUME.md                 交接与复现命令
└─ LICENSE                   GNU AGPL v3.0
```

主要作品目录（节选）：

```text
works/serial_phone/          v10 连载第 1 话《给明天的我》
works/serial_phone_ch2/      v11 连载第 2 话
works/serial_phone_ch3/      v11 连载第 3 话
works/yonkoma_summer/        v10 四格《盛夏的幽灵同学》
works/yonkoma_summer_v2/     v11 四格第 2 卷
works/himari_sketchbook/     v11 首部非动画媒材《向日葵的留白》
works/wind_letter_ink/       v11 最高均分《送风的人》
works/donkey_song/           v11 手织挂毯《驴子的歌》
works/shell_swap/            v11 手撕彩纸拼贴《刚刚好的家》
works/_baseline_v93/         v9.3 三作基线归档
```

每部作品目录：

```text
works/<work>/
  work.json                 风格、媒材、标题、后记、封面提示词与参数（含 prompt_version）
  cast.json                 角色 appearance / 物种 / 设定图 prompt / 场景
  name.json                 文字ネーム：页 → 版式；格 → 镜头/动作/背景/情绪/气泡
  picks.jsonl               每格候选选择记录与理由
  REVIEW.md                 8 维评审、硬伤、小瑕疵、返工与资产清单
  panels/                   终选面板 + candidates/ + _rejected/（本地）
  panels_hd/                HD 2× 面板（本地）
  pages/                    日/中成页 p01.png / p01_zh.png …（本地）
  covers/                   封面候选与叠字成品（本地）
  book/ qa/ out/            书籍页、联系表、PDF（本地）
```

## 快速开始

```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
cd F:\TEMP\anime\manga-forge

# 1) 校验文字ネーム（不耗 GPU）
& $py -X utf8 -m pipeline.qa --work works\shell_swap

# 2) 启动本地 ComfyUI（不跑图时请关闭；勿关闭用户其他应用）
& "C:\NEED_FOR_SYSTEM_CHR\.venv\Scripts\python.exe" F:\TEMP\anime\ComfyUI-MOSS\main.py --listen 127.0.0.1 --port 8002 --fp16-vae

# 3) 生成分镜候选（v11 示例）
& $py -X utf8 -m pipeline.generate --work works\shell_swap --stage panels --pages 1 --comfy http://127.0.0.1:8002

# 4) 对比候选并选稿
& $py -X utf8 tools\page_sheet.py --work shell_swap --page 1 --out D:\temp\ss_p1_sheet.jpg
& $py -X utf8 tools\pick.py --work works\shell_swap --id p01_01 --candidate 0 --note "理由"

# 5) 拼页与日/中写植
& $py -X utf8 -m pipeline.assemble --work works\shell_swap --edition both --pages 1

# 6) HD 放大、重拼成页、PDF
& $py -X utf8 tools\upscale_batch.py --works shell_swap --force --url http://127.0.0.1:8002
& $py -X utf8 tools\assemble_all.py --works shell_swap --edition both --workers 4
& $py -X utf8 tools\build_pdf.py --work works\shell_swap

# 7) 发布前门禁
& $py -X utf8 -m pipeline.qa --work works\shell_swap
& $py -X utf8 tools\audit_panels.py --work works\shell_swap --no-text
& $py -X utf8 tools\scan_text.py --work works\shell_swap --pages
```

> 路径与环境可按本机调整；更完整的命令、故障诊断与复现说明见 [`RESUME.md`](RESUME.md)、[`docs/V10_PROGRESS.md`](docs/V10_PROGRESS.md)、[`docs/V11_PROMPT_SYSTEM.md`](docs/V11_PROMPT_SYSTEM.md) 与 [`skill/manga-forge/SKILL.md`](skill/manga-forge/SKILL.md)。

## 文档导航

- [`docs/RUBRIC.md`](docs/RUBRIC.md)：8 维评分口径与发布门槛（含第 8 维「画面动感与镜头承接」）
- [`docs/V11_PROMPT_SYSTEM.md`](docs/V11_PROMPT_SYSTEM.md)：v11 自然语言提示词系统 + 32 节媒材实产与模型边界
- [`docs/CRAFT_BENCHMARK.md`](docs/CRAFT_BENCHMARK.md)：人类漫画课程与经典参考对标
- [`docs/STYLE_TOP20_BENCHMARK.md`](docs/STYLE_TOP20_BENCHMARK.md)：20 种绘画媒材对标
- [`docs/V10_PIPELINE.md`](docs/V10_PIPELINE.md)：v10 流水线设计
- [`docs/V10_AB_TESTS.md`](docs/V10_AB_TESTS.md)：画质/耗时 A/B 与 MOSS 修复验证
- [`docs/V10_PROGRESS.md`](docs/V10_PROGRESS.md)：v10 终版台账与复现命令
- [`docs/ITERATION_LOG.md`](docs/ITERATION_LOG.md)：迭代过程、事故与修复记录
- [`RESUME.md`](RESUME.md)：交接摘要

## 许可与版权

- 本项目（代码、文档、剧本与原创作品）除另有说明外，均以 **GNU Affero General Public License v3.0（AGPL-3.0）** 发布，详见 [`LICENSE`](LICENSE)。
- 第三方模型权重、LoRA 与工具不随本仓库分发，遵循各自模型卡与许可；本仓库不包含任何第三方参考漫画原页。
- 作品角色与故事均为原创；如引用或再分发本项目内容，请遵守 AGPL-3.0 并保留出处与许可声明。
