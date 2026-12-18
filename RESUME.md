# RESUME — manga-forge v10 终版（2026-12-18）

## 当前状态（2026-12-18 20:50 终版完成）

- **流水线**：v10 原位升级完成并固化 skill。16 套新版式模板；写植支持 `digital`/`box`/`shaky`/`whisper`/`anger`/`avoid` 等；页面 effects/overlay；生成质量分档（普通 0.54MP/8步/2候选、Hero 0.78MP/9步/3候选、small 0.42/7/2，`share>=0.42` 自动 Hero）；`generate.py` 的 `no_bubble_hint` 修复烘焙空白气球；工具链含 `scan_text`、`audit_panels`、`char_consistency`、`page_metrics`、`repair`(MOSS)、`ab_test`、`page_sheet`、`pick --note`、`make_book_pages`、`build_pdf`、`upscale_batch`（支持四格 `strips`，`compress_level=1`）、`assemble_all`、`contact_sheets`、`pick_cover`、`make_covers`。
- **四部全新全彩作品**（成果集中仅保留 1 篇四格；旧 v9.3 三作归档在 `works/_baseline_v93/`）：

| 作品 | 规格 | 终版均分 | 文件位置 |
|---|---|---:|---|
| `works/yonkoma_summer`《真夏の幽霊さん / 盛夏的幽灵同学》 | 唯一四格：4 页 8 条 32 格 59 气泡 | **9.04** | `REVIEW.md`、`out/yonkoma_summer_{ja,zh}.pdf` |
| `works/oneshot_sky`《空を縫う放課後 / 放学后缝补天空》 | 短篇：14 页 64 格 70 气泡 | **9.09** | `REVIEW.md`、`out/oneshot_sky_{ja,zh}.pdf` |
| `works/serial_phone`《明日のわたしへ / 给明天的我》 | 连载第 1 话：14 页 65 格 69 气泡 | **9.03** | `REVIEW.md`、`out/serial_phone_{ja,zh}.pdf` |
| `works/oneshot_hell`《地獄の面接、はじめます / 地狱面试，现在开始》 | 短篇：10 页 46 格 47 气泡 | **9.01** | `REVIEW.md`、`out/oneshot_hell_{ja,zh}.pdf` |

- 每作均已完成：每格 ≥2 候选对比淘汰（Hero 3 候选，`picks.jsonl` 记录理由，废弃候选在 `panels/_rejected/`）；全格 HD 2×（`panels_hd/`，207 张）；`assemble_all --edition both` HD 重拼日/中 84 页成页；封面 2 候选对比后叠字（四作均选 c1，`covers/cover_{ja,zh}.png`）；书籍页 `book/`（扉页/版权页/后记）；PDF 日/中各一版（封面→扉页→正文→版权页→后记，共 8/18/18/14 页）；`qa/pages_{ja,zh}.jpg` 终版联系表逐页复核。
- QA：`pipeline.qa` 四作均 `errors: 0 / warnings: 0`；`audit_panels --no-text` 207 张 0 小图 / 0 模糊 / 0 近重复；人工逐页复核无硬伤（无同格重复人物、无烘焙空白气球、无可读生成文字、无气泡压脸/挡关键道具）。
- 已知小瑕疵（详见各作 `REVIEW.md`）：sky p11_04 叠像风格化/p14_04 金鱼云较自由；serial 霓虹招牌抽象伪字符、p13 晨景偏黄昏、p11_04 未画光粒消散、p14_03 屏幕内文字由 digital 气泡代替；hell 贝露瞳色在 p02_04/p04_03/p09_04 特写漂移为绿（MOSS 改色致肤色变化，保留原版）；yonkoma 少量背景装饰纹理。
- 文档：`docs/V10_PROGRESS.md`（终版台账）、`docs/ITERATION_LOG.md`（v10 条目）、`docs/CRAFT_BENCHMARK.md`、`docs/V10_PIPELINE.md`、`docs/V10_AB_TESTS.md`。
- Skill：`skill/manga-forge/SKILL.md` 与 `C:\Users\chr\.agents\skills\manga-forge\SKILL.md` 已升级 v10 并同步。
- 归档：旧 v9.3 三作（`oneshot_lost`/`serial_tuesday`/`yonkoma_bed`）已恢复 v9.3 原貌并移入 `works/_baseline_v93/`。
- 版本控制：本地 git 提交文本/代码/配置/评审/基线归档（不推送远端）；HD 面板/成页/候选/PDF 等大图按 large-art 策略不入新提交，文件保留在本地磁盘。
- ComfyUI：收尾后停止，释放 GPU。

## 复现/续跑命令

```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
# ComfyUI（需要重跑时；勿关用户应用）
& "C:\NEED_FOR_SYSTEM_CHR\.venv\Scripts\python.exe" "F:\TEMP\anime\ComfyUI-MOSS\main.py" --listen 127.0.0.1 --port 8001 --fp16-vae
# QA
& $py -X utf8 -m pipeline.qa --work works\yonkoma_summer
& $py -X utf8 -m pipeline.qa --work works\oneshot_sky
& $py -X utf8 -m pipeline.qa --work works\serial_phone
& $py -X utf8 -m pipeline.qa --work works\oneshot_hell
# 终版成页（优先 panels_hd 2× 面板）
& $py -X utf8 tools\assemble_all.py --works yonkoma_summer,oneshot_sky,serial_phone,oneshot_hell --edition both --workers 4
# 联系表 / 封面 / 书籍页 / PDF
& $py -X utf8 tools\contact_sheets.py --work works\serial_phone --pages
& $py -X utf8 tools\pick_cover.py --work serial_phone --candidate 1
& $py -X utf8 tools\make_covers.py --work works\serial_phone
& $py -X utf8 tools\make_book_pages.py --work works\serial_phone
& $py -X utf8 tools\build_pdf.py --work works\serial_phone
# HD 放大（逐作跑；约 4s/格）
& $py -X utf8 tools\upscale_batch.py --works serial_phone --force
```

详细过程、事故、关键经验（`no_bubble_hint` 根因、同格重复人物、MOSS 可用/不可用清单、气泡网格/半径调位、name.json 并发写覆盖、pick 索引规则）见 `docs/V10_PROGRESS.md` 与 `docs/ITERATION_LOG.md`。
