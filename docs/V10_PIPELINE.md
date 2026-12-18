# V10 流水线设计（8.3 → 9.0–9.5）

> 原位升级 `F:\TEMP\anime\manga-forge`；v9.3 三作与 commit `78abe82` 保留为对照基线。
> 新作品写入 `works/<new_id>/`；全项目最终只保留 1 篇四格（重建 `yonkoma_bed` 槽位）。

## 1. 版本目标
- 单作 7 项均分 ≥ 9.0（冲 9.5），无分项 < 8.5，ネーム/角色一致性/整体感/AI 痕迹 ≥ 9.0。
- 硬伤 0、伪文字 0、复用分镜 0；每格 ≥2 候选对比留档（Hero ≥3）。
- 指标进入经典参考区间（每页 4–6 格、主格 25–45%、倍率 ≥1.8、斜切/出血每话 2–4 处等）。

## 2. name.json schema v2（向后兼容 v9.3）

页面级新增（可选）：
- `page_role`: `hook | establish | dialogue | escalate | action | quiet | climax | afterglow`
- `chapter_label` / `double_spread`（预留）
- `overlays`: 页面级程序化文字/装饰（标题、旁白条）
- `avoid_regions`: 页面级避让区（页面归一化坐标）

分镜级新增（可选）：
- `camera`: 焦段/俯仰/荷兰角/透视缩短（例如 "35mm low-angle, strong foreshortening"）
- `composition`: 构图指令（对角线、三分法、前中后景、引导线、负空间）
- `lighting`: 光位/时间/色温（"backlit dusk, rim light, sodium orange"）
- `expected_people`: 画面中应有的人物数量（含背景人）
- `quality`: `hero | normal | small`（控制分辨率/步数/候选数）
- `use_refs`: true 时走参考条件通道
- `text_plan`: 画面内需可读文字列表（每项会由 `overlays` 程序叠加）
- `overlays`: 分镜内 diegetic text（招牌/账本/手机屏/书封）`{text_jp,text_zh,box:[x,y,w,h] 0-1 面板归一化,style:"sign|paper|screen|stamp",color,font}`
- `effects`: 程序化效果 `[{type:"speed_lines|focus_lines|flash|vignette|tone", intensity, ...}]`
- `props_continuity`: `{prop, state}` 或页面级连续性列表
- `avoid_regions`: 分镜内气泡避让区（面板内 0–1 坐标，如 `[0.42,0.16,0.22,0.26]` 表示脸部）
- `bubble_safe`: 面板级开关

作品级 `work.json` 新增：
- `panel_megapixels` / `panel_min_megapixels` / `panel_steps`：普通格画质档
- `hero_megapixels` / `hero_steps` / `hero_candidates`：Hero 格画质档
- `quality_tier`: `v10`（默认）；panel `quality` 缺省时：大格/主格（面积 share ≥ 0.22 或 box_mp ≥ 0.20）→ hero，其余 normal
- `candidate_default`: 2；`text_guard`: true（默认开启正向 no-text 约束）
- `overlay_fonts` / `book`: 书籍设计配置（扉页/版权页/后记/章扉）

## 3. 版式引擎 v2（layout.py / assemble.py）
- 新模板空间：`space: "content" | "page"`；`bleed: true` 面板延伸到页边（或跳过边框），支持任意多边形。
- 新模板（v10 追加，约 15 套）：
  `t1_splash_full`（整页出血单格）、`t2_split_bleed`、`t3_silent_bleed`、`t3_band_bleed`、
  `t4_diag_action`（整页斜切四格）、`t4_bleed_hero`（出血大格+3 小格）、`t4_inset_action`、
  `t5_diag_action`、`t5_band_bleed`、`t5_2_1_2_bleed`、`t5_slant_fan`、
  `t6_dense_dialog`、`t6_slant_action`、`t7_gag_beat`、`t5_vertical_peel`。
- assemble：绘制顺序按 panel index（透明边框自动处理）；多边形出血格不画边框；程序化 effects/diegetic overlays 在气泡之前绘制；气泡避让区自动位移。

## 4. 写植引擎 v2（lettering.py）
- 新气泡形态：`shaky`（手绘抖动椭圆）、`anger`（爆筋/火焰状）、`weak`（虚线/小尾）、`digital`（方角/切角）、`narration_box` 变体；默认 speech 气泡加极轻抖动（可关）。
- `avoid_regions` 自动避让：在面板可行域内网格搜索最小位移，避开脸/关键道具矩形；气泡仍夹在面板内。
- 日文竖排：禁则处理加强、标点悬挂、末尾长音处理、縦中横数字；中文均衡断行（避免孤字/2 字尾行）。
- 扩字体（本地已有 KaiseiDecol / NotoSerif / YujiSyuku 等；如可下载补充 OFL 字体）。
- SFX：多风格（black/white/color/gradient 边框）、可旋转弧线、每字随机抖动，已在；新增拟态词竖排优化。

## 5. 生成引擎 v10（generate.py / comfy.py）
- Prompt 组装顺序：style/override → shot/angle → camera/composition → action → emotion → characters → setting/background/lighting → text_guard → avoid hint → no-border/no-text suffix。
- 画质档：normal（0.45–0.5MP、7–8 步、2 候选）、hero（0.7–0.9MP、8–10 步、3 候选）、small（0.34–0.4MP、6–7 步、2 候选）。按面板 box 面积与 `quality` 字段选档。
- 参考条件：`panel_mode: t2i` 默认；`use_refs` 面板或 `panel_mode: ref` 走 `krea_ref`（角色 sheet/锚点/场景）；A/B 测试后决定 Hero 格是否用 ref。
- repair 通道：`tools/repair.py` 调 `moss_edit`（指令式局部修复：去文字、去多余人物、修手、改表情、纠脸），先用 5–10 个旧问题格验证。
- A/B 测试（`tools/ab_test.py`）：steps、megapixels、LoRA（`krea2_manga_colorize_fix` / `krea2_retroanime` / V4NSOUL / style_reference）在同一 prompt 上对比画质/耗时，结果写 `docs/V10_AB_TESTS.md`。
- 失败自动重试：`tools/gen_page.py` 包装 `pipeline.generate --pages N`，自动重启 ComfyUI?（不主动关用户进程；必要时提示）。

## 6. QA 工具链 v2（tools/）
- `scan_text.py`：MangaOCR 对面板/候选做文字扫描（全图+2×2 分块；输出文本+平均置信度），命中疑似文字→标红；人工复核。
- `audit_panels.py`：bubble detector（`comic-speech-bubble-detector.pt`）检测 AI 生成气泡；面板清晰度/分辨率/近重复/空白检测；输出每页红旗报告。
- `char_consistency.py`：按角色汇总所有出场面板的 contact sheet（供人工一致性审图）。
- `page_metrics.py`：汇总 `name.json` 的版式/镜头/文本指标 vs 参考画像，输出报告。
- `make_book_pages.py`：生成扉页/版权页/后记/目录等书籍页。
- `pick.py` 增强：`--note` 记录选择理由到 `picks.jsonl`；支持 `--sheet` 生成候选对比图。

## 7. 门禁（每页/每部）
1. name 校验 0 errors；2. 每格候选 ≥2 并留对比记录；3. `scan_text` 无未解释文字；4. `audit_panels` 无 AI 气泡/重复/空白；5. 人工审图：脸/手/道具/构图/背景；6. 气泡/旁白不压脸不压关键道具（avoid_regions + 目检）；7. 成页日/中一致；8. 页评分 ≥ 8.5（任一 <8.5 返工），作品 7 项 ≥ 9.0。
