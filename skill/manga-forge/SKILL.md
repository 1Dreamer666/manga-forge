---
name: manga-forge
description: 用「人类漫画制作流程 + AI 单格作画」制作真正像漫画的作品：故事→角色锚点→文字ネーム（分镜脚本）→参考条件生成分镜→程序拼页与写植→QA 迭代。适用于制作短篇/连载/四格漫画、写漫画分镜或ネーム、设计漫画分镜与翻页钩子、修复 AI 漫画画面重复/没有剧情连续感/格子呆板/角色漂移/文字乱码/气泡压脸等问题。触发词：漫画制作、AI 漫画、漫画分镜、ネーム、四格漫画、短篇漫画、连载漫画、manga workflow、manga panel、manga name、manga layout、分镜脚本、翻页钩子、角色一致性、漫画写植、漫画生成流程。v10。
---

# manga-forge：AI 漫画制作 Skill（v10，2026-12-18）

核心信条：**AI 只画「单格画面」；故事、ネーム、分镜、拼页、气泡写植、QA 由人/程序控制。**
不要整页生成漫画，不要让图像模型写字，不要用固定网格 + 立绘复用冒充漫画。

## 项目位置与运行环境

- 工程：`F:\TEMP\anime\manga-forge`（工作目录固定在此）
- Python：`D:\Program_files\anaconda\envs\MangaNinjia\python.exe`（下文 `$py`）
- ComfyUI：`F:\TEMP\anime\ComfyUI-MOSS\main.py`，端口 `http://127.0.0.1:8001`；`--fp16-vae`，6 GB 显存可按需 `--lowvram`。不跑图时关闭。
- v10 作品：`works/yonkoma_summer`（唯一四格，4 页 32 格）、`works/oneshot_sky`（14 页 64 格）、`works/serial_phone`（14 页 65 格）、`works/oneshot_hell`（10 页 46 格）；旧 v9.3 三作归档在 `works/_baseline_v93/`。
- 外部参考漫画页只存 `D:\Datum\TEMPDIR\opencode\refs_*`，**绝不入库/外发**。

## 硬规则（每一条都曾决定成品分数）

1. 每页 3–5 格（四格固定 4 条×2 条=8 格/页），单页 ≤7 格；四格严格起承转合，第 4 格抖包袱。
2. 每页至少 1 个主格（页面积 25%–55%）；页内禁止连续 3 格同一景别；每页至少 1 个反应/局部格。
3. 新场景首格必须 wide/establishing；两人对话保持左右站位（180° 轴线）；同一角色跨格外观/服装/瞳色/标志物一致。
4. 每页最后一格有翻页钩子（`page_turn`）；下一页第一格回答或升级。
5. 每格必须有 `shot`/`angle`/`action`/`characters`/`background`/`emotion`；`expected_people` 写清人数（0/1/2/3）。台词只放 `bubbles`，不混入画面 prompt。
6. 画面 prompt 必带 `no text / no letters / no speech bubbles`；所有文字（对白/旁白/电子消息/招牌/标题）后期写植。
7. **每格 ≥2 候选对比淘汰**（Hero 格 3 候选）；禁止复用同一张分镜；`pipeline.qa --panels` 近重复必须为 0。
8. 默认全彩；成果集中四格作品最终只留 1 篇。
9. 角色/人数一致：**同格绝不允许同一角色重复出现**（前景大头+背景全身、大脸+小人、左右各一个同角色都不行）；发现即淘汰、改 prompt 重生成或 MOSS 去重。
10. **无烘焙空白气球/文字**：成品 raw 面板中不能有 AI 画的空白气球、对白框或可读伪文字。气泡全部由 `pipeline.assemble` 写植。

## v10 流水线能力速查

- 版式：`pipeline/layout.py` 16 套 `PAGE_TEMPLATES`（`t4_bleed_hero`、`t5_bleed_action`、`t5_big_right_4`、`t5_big_left_4`、`t5_1_2_2`、`t5_2_1_2`、`t5_classic`、`t4_big_right_3`、`t4_big_left_3`、`t3_silent_bleed`、斜切/出血/竖列…）。`compute_layout(layout)` 返回 boxes，**顺序与 name.json `panels` 数组一一对应**（例如 t5_2_1_2 依次是左上、右上、中通栏、左下、右下——以实际拼页为准）。
- 写植：`pipeline/lettering.py` 支持 JP 竖排 / ZH 横排；气泡类型 `speech / shout / thought / whisper / narration / small / box / digital / shaky / anger`；`pos`（0–1 中心）、`tail`（0–1 说话人位置）、`size`（整体缩放）、`font_size`（逐条字号）、`min_font_size`、`avoid`。`digital` 是八角电子消息框，`box` 是方形广播/告示框。
- 页面特效：`pipeline/effects.py`（focus_lines/speed_lines/flash/glow/vignette）、`pipeline/overlay.py`（招牌/纸张/屏幕/印章等场景内文字，quad 透视）。
- 生成：`pipeline/generate.py` 质量分档——普通 `panel_megapixels 0.54 / steps 8 / 2 候选`；Hero `hero_megapixels 0.78 / steps 9 / 3 候选`；small `0.42/7/2`；`share >= 0.42` 自动 hero，或 name.json 显式 `quality: "hero"`/`"small"`。支持 `no_bubble_hint: true`、`expected_people`、`crowd_policy`、`appearance_override`、`text_guard`、`use_refs`、`crop`、`flashback`。
- **关键开关 `no_bubble_hint`**：`generate.py` 的 `bubble_composition_hint` 会把气泡位置翻译成 “Leave clean negative space at ... for a later speech balloon”，模型经常理解成「在留白处画一个空白奶油色气球」。若候选反复出现烘焙空白气球：在 name.json 该 panel 加 `"no_bubble_hint": true`，删掉 composition 里 “box bubble at upper left” 等字样，并在 action 末尾加 `no speech balloons, no empty balloons, no text`，然后重生成。
- QA 工具：`tools/scan_text.py`（YOLO 气泡/文字检测 + MangaOCR 取证）、`tools/audit_panels.py`（文本命中/近重复/分辨率/锐度）、`tools/char_consistency.py`（颜色/一致性统计）、`tools/page_metrics.py`、`tools/page_sheet.py`（候选对比图）、`tools/pick.py`（`--note` 写 picks.jsonl）、`tools/contact_sheets.py`（`--candidates` / `--pages`）、`tools/repair.py`（MOSS 局部编辑）、`tools/ab_test.py`。
- 成书：`tools/make_book_pages.py --work works/<id>`（扉页/版权页/后记，后记读 work.json `afterword_jp/zh`）；`tools/build_pdf.py --work works/<id>` 输出 `out/<id>_ja.pdf` / `_zh.pdf`（cover → book_title → pages → book_credits → book_afterword）。
- HD：`tools/upscale_batch.py --works <id>[,<id>] --force`（RealESRGAN_x4plus_anime_6B，输出 `panels_hd/<pid>.png` 2×；支持 yonkoma 的 `strips` 结构）。**逐作跑**，单次别合并全部作品以免 ComfyUI prompt 过大。`tools/assemble_all.py --works a,b --edition both --workers 4` 调 `pipeline.assemble`（自动优先 `panels_hd/`）。
- 封面：`pipeline.generate --stage covers --force` 生成 2 候选 `covers/candidates/cover_c{0,1}_s*.png` → 目检对比 → `tools/pick_cover.py --work <id> --candidate N` → `tools/make_covers.py --work works/<id>` 叠标题导出 `cover_ja.png` / `cover_zh.png`。

## 标准工作流

### 1. 企画与文字ネーム
- 写 `work.json`（标题/风格 `style_prompt`/`negative`/配色/`afterword_jp/zh` 等）、`cast.json`（角色 `appearance` + `sheet_prompt` + `anchor_prompts`）、`name.json`（pages → panels/strips，含气泡与 SFX）。
- 用 `build_*.py` 生成 name.json（脚本存 `D:\Datum\TEMPDIR\opencode\forge_tests\`）；旁白/对白/中文版一次写全。
- 校验：`& $py -X utf8 -m pipeline.qa --work works/<id>` 必须 `errors: 0`，warning 逐条看（主格占比、连续同景别、长气泡）。

### 2. 参考图
```powershell
& $py -X utf8 -m pipeline.generate --work works/<id> --stage refs --dry-run
& $py -X utf8 -m pipeline.generate --work works/<id> --stage refs
```
逐张检查 `refs/`：单人、白底、干净线稿平涂、无文字/无边框/无多余人物；不合格重生成，坏参考比没参考更糟。

### 3. 分镜生成与审图 pick
```powershell
& $py -X utf8 -m pipeline.generate --work works/<id> --stage panels --pages 1 --force
& $py -X utf8 -m pipeline.generate --work works/<id> --stage panels --only p05_02 --force --seed 6100 --candidates 3
& $py -X utf8 tools\page_sheet.py --work <id> --page 5 --out D:\Datum\TEMPDIR\opencode\forge_tests\<id>_p5_sheet.jpg --cols 3 --cell-w 400
```
- 审图优先级：① 同格重复人物/多余人物；② 烘焙空白气球/伪文字；③ 角色外观（发色/瞳色/发夹/服装/耳机/尾巴等）与人数；④ 脸/手/关键道具是否完整（裁切是否切头）；⑤ 构图与站位；⑥ 画面清晰度/风格统一。
- `pick.py` 按 `sorted(candidates.glob(f"{pid}_c*_s*.png"))` 的全量排序索引取候选。**重生成前先把旧候选移到 `panels/_rejected/`**，否则新旧候选混排索引错位。每次 pick 写 `--note`（理由/淘汰点）。
- 重生成时若模型反复犯同一错误，必须改 name.json 的 `action`/`composition`（例如加 “EXACTLY N PEOPLE TOTAL … no second figure, no foreground portrait, no duplicate, no girl beside him”），并设 `no_bubble_hint: true`；别只换 seed 硬抽。
- 生成进程排队时：多个后台 generate 同时跑会各自按批提交 ComfyUI，单图有效速度 ~20–30s，整批 10–12 张 wall-clock 可达 5–8 分钟；不要在 name.json 被后台 patch 写入的同时跑前台 patch（见下）。

### 4. 拼页、写植与气泡 QA（最高频返工项）
```powershell
& $py -X utf8 -m pipeline.assemble --work works/<id> --edition both --pages 5
```
- 每页拼完**必须 `read` 拼好的 `pages/pXX.png` 和 `pXX_zh.png`** 检查气泡：不盖脸/眼睛/嘴/关键道具（手机、金针、速写本、合同、线轴、发夹、文件夹）；气泡尾巴指向说话人；读序符合漫画右→左。
- 发现压脸：`grid_panels.py <work> <out.jpg> <pid...>` 生成 10% 网格图定位；`bubble_geom.py <work> <page>` 输出 ja/zh 的拟合半径和包围框（**zh 横排气泡通常更宽或更矮，必须两种语言都核算**）；然后写 `patch_*.py` 改 `pos` / `tail` / `font_size` / `size` / `crop`（crop 形如 `[0.5, 0.24]`，y 越小裁切越靠上，用于救被裁掉的头部），重拼并重读 ja/zh。
- 长句默认 27 号在 500–700px 宽面板里半径可达面板 0.15–0.25，必然压脸；应设 `font_size: 16–22` 并放到人物外侧留白/天空/身体衣服区；`shout`/`digital` 同理。
- **name.json 并发写覆盖**：所有改 name.json 的 patch 脚本必须**串行执行**；后台命令里若包含 patch + generate，前台绝不能再跑另一个 patch（曾两次丢改动）。
- 四格：`fonts_override {font_size: 22, min_font_size: 12}`；名称/标题/拟声由程序写植。`no_bubble_hint` 四格同样适用。

### 5. MOSS-Image-Edit 局部修复（`tools/repair.py`）
```powershell
& $py -X utf8 tools\repair.py --src <src.png> --out <out.png> --instruction "..." --mp 0.55 --steps 30 --seed 81
```
- MOSS 走 ComfyUI 队列，纯 GPU ~110s，但可能排队 10–15 分钟；输出常带轻微重构图（可能裁边/放大），必须与原图对比后再采纳。
- 已验证**有效**：恐怖鬼脸、融化幽灵、去掉同格多余的第二个人/远处小人（如 ys_p03_08、sp_p05_02、sp_p11_01）、把黄蝴蝶结改成白浴巾蝴蝶结（ys_p04_04）。
- 已验证**不可靠/不要用**：命令“去掉空白气球”会保留成彩色气球或额外加小鬼；命令改眼瞳颜色会把皮肤整体变色；删除背景人物时若未精确描述位置可能删错人。失败就丢弃，改 prompt 重生成或换候选。
- 采纳 MOSS 版：拷到 `panels/candidates/<pid>_cN_s<seed>.png`，`pick.py --candidate N --note "FINAL: MOSS ..."`，负索引候选先整理好。

### 6. 硬伤审计、HD 与终版成页
```powershell
& $py -X utf8 tools\audit_panels.py --work works/<id> [--json out.json]
& $py -X utf8 tools\upscale_batch.py --works <id> --force
& $py -X utf8 tools\assemble_all.py --works yonkoma_summer,oneshot_sky,serial_phone,oneshot_hell --edition both --workers 4
& $py -X utf8 tools\contact_sheets.py --work <id> --pages
```
- 全 pick 后先跑 `audit_panels`（检查文本命中/近重复）与 `pipeline.qa --panels`；再逐作 HD 放大（2×，输出 `panels_hd/`），`assemble_all` 自动用 HD 面板重拼所有页的 ja/zh，`contact_sheets --pages` 生成 `qa/pages_ja.jpg` / `pages_zh.jpg` 终检；抽查若干成页清晰度与气泡。
- 单作 64 格 HD 约 4–6 分钟（~4s/格）；`upscale_batch` 在整批结束时统一落盘，不要因 `panels_hd` 暂为 0 误判卡死。

### 7. 封面、书籍页、PDF、评审
```powershell
& $py -X utf8 -m pipeline.generate --work works/<id> --stage covers --force
& $py -X utf8 tools\pick_cover.py --work <id> --candidate 1
& $py -X utf8 tools\make_covers.py --work works/<id>
& $py -X utf8 tools\make_book_pages.py --work works/<id>
& $py -X utf8 tools\build_pdf.py --work works/<id>
```
- 封面 2 候选对比：优先顶部留白足够（标题条约占顶部 16%–28%）、主角脸部完整不遮挡、无伪文字/多余人物。标题由 `make_covers` 程序叠加。
- `REVIEW.md` 按 `docs/RUBRIC.md` 7 维评分（故事与节奏、ネーム/分镜演出、角色一致性、画面表现力、文本与写植、漫画整体感、AI 痕迹控制），写清均分、硬伤清单（目标 0 硬伤）、已知小瑕疵、返工清单与资产清单；目标均分 ≥9.0（冲 9.5），无单项 <8.5，核心四项 ≥9.0。
- 最终作品集只保留 1 篇四格；旧基线移入 `works/_baseline_v93/`。HD 面板/成页/封面候选属大图，按 large-art 策略不入库（只提交文本/代码/name/pick 记录/REVIEW/PDF 等既有策略）。

## 提示词与常见故障诊断

| 症状 | 根因 | 处理 |
|---|---|---|
| 烘焙空白奶油色气球 | `bubble_composition_hint` / composition 写了 box bubble/negative space | panel 加 `"no_bubble_hint": true`，重写 composition 去掉 bubble 字样，加 `no speech balloons, no empty balloons, no text`；MOSS 去气球不可靠 |
| 同格重复同一角色（前景大+背景小 / 左右两个） | prompt 未锁人数，模型习惯画“特写+全景” | 改写 action/composition 明确 `EXACTLY N PEOPLE TOTAL ... no foreground portrait, no second figure, no duplicate`，必要时 3 候选；或 MOSS 去掉多余一人 |
| 背景多出同学/路人 | 未写空教室/无其他人 | 加 `empty classroom, no other students, no one in background`，设置 `no_bubble_hint` 防止气泡提示干扰 |
| 甩发色/瞳色/制服错 | 角色描述不足或被同格他人污染 | action 里重写该角色全部关键锚点（黑鲍伯+红回形针发夹+琥珀眼+青绿开衫等）；`appearance_override` 补强；参考图确认无误 |
| 裁切切掉头/气泡压脸 | fit_rect 默认 focus `[0.5,0.38]` 或气泡半径过大 | 调 `crop` focus y（如 `[0.5,0.24]` 保留上部头部）；`bubble_geom` 算半径→设 `font_size` 16–22 并移 `pos` 到留白/身体侧 |
| 长句气泡盖脸 | 默认 27 号半径 0.15–0.25 | 拆句/设 `font_size` 16–20；四格全局 22/12 |
| 电子消息/旁白框盖脸 | `digital`/`box` 框不自带避让 | 放面板角落天空/背景或躯干，尾巴指向手机/说话人；zh 版单独复核 |
| ComfyUI 6GB OOM/慢 | 多 prompt 并发或分辨率过大 | 普通 0.54MP/8 步、Hero 0.78MP/9 步；单进程批量提交；重启 ComfyUI 并释放内存 |
| 后段作品污染 name.json 改动 | 并行 patch 写同一 json | 串行 patch；每次 patch 后打印校验字段/关键气泡 pos |

## 停止与清理

- 不跑 GPU 时停掉 8001 端口 ComfyUI 进程并确认 `nvidia-smi` 0 MiB；**绝不关闭用户应用**（Edge/ChatGPT 等）。
- 不把参考漫画、受版权保护素材、模型权重提交进项目；不推送远端（除非用户明确要求）。
- 大量生成前先 `--dry-run` 报数量与预计时间；长跑时保存 `docs/V10_PROGRESS.md` 与 RESUME 交接状态。
