# V10 终版进度台账（2026-12-18 收尾）

> 目标：原位升级 `manga-forge`，全新作品（不限数量做到 9+），均分 ≥9.0（冲 9.5），唯一四格重建；长跑多轮。
> 基线：v9.3（commit `78abe82`）oneshot 8.33 / serial 8.37 / yonkoma 8.1；旧三作已归档至 `works/_baseline_v93/`。
> 最终成果：4 部全新全彩作品，共 **42 页 / 207 格**，全部均分 ≥9.0；成果集中仅保留 1 篇四格（`yonkoma_summer`）。

## 最终作品集

| 作品 | 类型 | 页/格/气泡 | 均分 | 封面 | PDF（日/中） |
|---|---|---|---:|---|---|
| `yonkoma_summer`《真夏の幽霊さん / 盛夏的幽灵同学》 | 四格（唯一） | 4 页 / 32 格 / 59 气泡 | **9.04** | c1（顶部留白、两人完整） | `out/yonkoma_summer_{ja,zh}.pdf` |
| `oneshot_sky`《空を縫う放課後 / 放学后缝补天空》 | 短篇 | 14 页 / 64 格 / 70 气泡 | **9.09** | c1（彩虹缝合线横贯云层） | `out/oneshot_sky_{ja,zh}.pdf` |
| `serial_phone`《明日のわたしへ / 给明天的我》 | 连载第 1 话 | 14 页 / 65 格 / 69 气泡 | **9.03** | c1（雨夜裂纹手机倒影） | `out/serial_phone_{ja,zh}.pdf` |
| `oneshot_hell`《地獄の面接、はじめます / 地狱面试，现在开始》 | 短篇 | 10 页 / 46 格 / 47 气泡 | **9.01** | c1（顶部米白墙容纳标题条） | `out/oneshot_hell_{ja,zh}.pdf` |

- 硬伤 0（每部 `works/<id>/REVIEW.md` 列明 7 维评分、已知小瑕疵、返工记录、资产清单）；`pipeline.qa` 四作均 **0 errors / 0 warnings**。
- 候选：每格 ≥2 候选对比淘汰（Hero 格 3 候选），全部 pick 理由落盘 `picks.jsonl`；废弃候选在 `panels/_rejected/`（不入库）。
- HD 2×：`panels_hd/<pid>.png` 共 207 张（RealESRGAN_x4plus_anime_6B，逐作批量）；最终成页由 `tools/assemble_all.py --edition both` 自动取 HD 重拼（日/中 42 页×2）。
- 封面：每作 2 候选对比后 `pick_cover` + `make_covers` 叠字导出 `cover_ja.png` / `cover_zh.png`。
- 书籍页：`book/book_{title,credits,afterword}_{ja,zh}.png`（`tools/make_book_pages.py`，后记读 `work.json` 的 `afterword_jp/zh`）。
- PDF：`tools/build_pdf.py`（封面 → 扉页 → 正文 → 版权页 → 后记），每作日/中两版。
- QA：`audit_panels --no-text` 四作 207 张 0 小图 / 0 模糊 / 0 近重复；`contact_sheets --pages` 生成 `qa/pages_{ja,zh}.jpg` 并逐页复核。
- 归档：`works/_baseline_v93/{oneshot_lost,serial_tuesday,yonkoma_bed}`（保留 v9.3 原貌）；当前 `works/` 只含四部新作 + `_baseline_v93/`。

## 完成的基础设施（v10）

- [x] 文档：`docs/CRAFT_BENCHMARK.md`、`docs/V10_PIPELINE.md`、`docs/V10_AB_TESTS.md`、`docs/V10_PROGRESS.md`
- [x] 版式 v2：`pipeline/layout.py` 16 套 `PAGE_TEMPLATES`（斜切/出血/竖列/双斜切等）；`assemble.py` 集成 effects/overlays/avoid，优先 `panels_hd/`
- [x] 写植 v2：`pipeline/lettering.py` 新增 `digital`/`shaky`/`anger` 等气泡、手绘抖动、avoid 避让、中文行尾均衡；`pipeline/overlay.py`、`pipeline/effects.py`
- [x] 生成 v10：`pipeline/generate.py` 质量分档（普通 0.54MP/8 步/2 候选；Hero 0.78MP/9 步/3 候选；small 0.42/7/2；`share>=0.42` 自动 Hero 或显式 `quality:"hero"` 优先）、`no_bubble_hint`（跳过导致烘焙空白气球的 negative-space 提示）、`text_guard`、`crowd_policy`、`expected_people`、`appearance_override`、`use_refs` 混合通道；`comfy.py: moss_edit`
- [x] 工具链：`scan_text.py`、`audit_panels.py`、`char_consistency.py`、`page_metrics.py`、`repair.py`（MOSS）、`ab_test.py`、`pick.py --note`、`page_sheet.py`、`grid_panels.py`/`bubble_geom.py`（`D:\Datum\TEMPDIR\opencode\forge_tests\` 辅助脚本）、`make_book_pages.py`（版权页/后记动态化）、`build_pdf.py`、`upscale_batch.py`（支持四格 `strips`；`compress_level=1` 加速落盘）、`assemble_all.py`、`contact_sheets.py`、`pick_cover.py`、`make_covers.py`
- [x] Skill：`skill/manga-forge/SKILL.md` 与 `C:\Users\chr\.agents\skills\manga-forge\SKILL.md` 已升级 v10（no_bubble_hint、重复人物诊断、气泡网格/几何定位流程、MOSS 可用/不可用清单、HD/PDF/评审流程）

## 关键经验/决策（v10）

- **烘焙空白气球根因**：`generate.py` 的 `bubble_composition_hint` 把气泡位置翻译成 “Leave clean negative space at ... for a later speech balloon”，模型会直接画空白奶油色气球；在 panel 加 `no_bubble_hint: True`、删掉 composition 的 “box bubble at upper left” 等词并加 `no speech balloons / no empty balloons / no text` 后重生成即可清除（p01_02/p01_03 等验证）。
- **同格重复人物高发**：模型偏爱「前景大头 + 背景全身」「大脸 + 旁边站一个小人」「前景大 + 远处同角色分身」。必须改写 action/composition 锁死人数（`EXACTLY N PEOPLE TOTAL ... no second figure, no duplicate, no foreground portrait`）后重生成 2–3 候选；或 MOSS 精确删去多余一人（ys_p03_08、sp_p05_02、sp_p11_01 成功）。
- **气泡压脸是最高频返工项**：story 默认 27 号在 500–700px 宽面板长句半径可达 0.15–0.25，zh 横排更宽。流程固定为 pick → assemble → `read` 整页 ja/zh → `grid_panels.py`（10% 网格）+ `bubble_geom.py`（ja/zh 拟合半径/包围框）→ 串行 patch `pos/tail/font_size`（长句 16–22 号）或 `crop` → 重拼 → 重读 ja/zh。四格全局 `fonts_override {font_size: 22, min_font_size: 12}`。
- **name.json 并发写入覆盖**：曾两次因后台 patch+generate 与前台 patch 并行导致改动被覆盖；所有改 name.json 的操作必须串行。
- **MOSS-Image-Edit（30 步 CFG4 0.55MP，纯 GPU ~110s，排队可达 10–15 分钟）**：局部改色（眼瞳→金）曾两次导致肤色整体变色（舍弃并保留原版作已知小瑕疵）；去空白气球指令不可靠（保留为彩色气球或加小鬼）；能成功去多余人物、换蝴蝶结等。采纳前必须与原图逐项比对，注意输出可能轻微重构图/裁边。
- **候选索引**：`pick.py` 按 `sorted(candidates.glob(f"{pid}_c*_s*.png"))` 全量排序，不同 seed 同名 c 编号会混排；重生成前必须把旧候选移到 `_rejected/`。
- **Picture→HD 成本**：v10 实测 RealESRGAN 64 格纯 GPU ~4 分钟、207 格总计 ~14 分钟（~4s/格）；保存 PNG `optimize=True` 是瓶颈，改 `compress_level=1` 后落盘速度大幅提升。
- **流程纪律**：审图发现硬伤立即淘汰、不将就；HD 前把全部气泡/裁切解决；最终联系表逐页复核 ja/zh。

## 复现/续跑命令

```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
# 1) ComfyUI（勿关用户应用）：端口 8001
& "C:\NEED_FOR_SYSTEM_CHR\.venv\Scripts\python.exe" "F:\TEMP\anime\ComfyUI-MOSS\main.py" --listen 127.0.0.1 --port 8001 --fp16-vae
# 2) QA / 审图 / pick
& $py -X utf8 -m pipeline.qa --work works\serial_phone
& $py -X utf8 tools\page_sheet.py --work serial_phone --page 5 --out D:\Datum\TEMPDIR\opencode\forge_tests\sp_p5_sheet.jpg --cols 3 --cell-w 400
& $py -X utf8 tools\pick.py --work works\serial_phone --id p05_02 --candidate 3 --note "..."
# 3) 气泡定位与拼页
& $py -X utf8 D:\Datum\TEMPDIR\opencode\forge_tests\grid_panels.py serial_phone out.jpg p14_01 p14_02 p14_05
& $py -X utf8 D:\Datum\TEMPDIR\opencode\forge_tests\bubble_geom.py serial_phone 14
& $py -X utf8 -m pipeline.assemble --work works\serial_phone --edition both --pages 14
# 4) 终版 HD / 成页 / 联系表 / 封面 / 书籍页 / PDF
& $py -X utf8 tools\upscale_batch.py --works serial_phone --force
& $py -X utf8 tools\assemble_all.py --works yonkoma_summer,oneshot_sky,serial_phone,oneshot_hell --edition both --workers 4
& $py -X utf8 tools\contact_sheets.py --work serial_phone --pages
& $py -X utf8 tools\pick_cover.py --work serial_phone --candidate 1
& $py -X utf8 tools\make_covers.py --work works\serial_phone
& $py -X utf8 tools\make_book_pages.py --work works\serial_phone
& $py -X utf8 tools\build_pdf.py --work works\serial_phone
# 5) 审计
& $py -X utf8 tools\audit_panels.py --work works\serial_phone --no-text
```

## 已知小瑕疵汇总（详见各作 REVIEW.md）

- yonkoma_summer：个别背景小物低对比装饰纹理；MOSS 浴巾蝴蝶结边缘纹理略软。
- oneshot_sky：p11_04 星空缝合叠像略偏插画化；p14_04 金鱼云形状较自由。
- serial_phone：p09_04/p13_03 霓虹店招抽象块状伪字符；p13 晨景偏黄昏/雨夜感；p11_04 另一个瑠衣未画成光粒消散（用星空光效暗示）；p14_03 未画手机屏幕内文字（由 digital 气泡写植）。
- oneshot_hell：贝露瞳色在 p02_04/p04_03/p09_04 特写漂移为绿/薄荷绿（其余金色；MOSS 改色致肤色变化故保留原版）；写字板少量抽象线条纹理；p05_01 色调略偏暖红。
