# V10 A/B 测试与 MOSS 修复验证（2026-12-18）

## 1. 画质/速度 A/B（`tools/ab_test.py`，旧 oneshot p01_01 提示词，seed 12345，单批共享加载）

| 组 | 设置 | 尺寸 | 耗时 | 观察 |
|---|---|---|---:|---|
| A | 0.36 MP / 6 步 / 无 LoRA（v9.3 基线） | 736×512 | 4 图合计 185.8s（46.5s/张） | 可用；线条/细节略简 |
| B | 0.50 MP / 8 步 / 无 LoRA | 864×576 | 同上批 | 细节更稳，推荐给普通格 |
| C | 0.72 MP / 9 步 / 无 LoRA | 1024×704 | 同上批 | 细节更好，Hero 格可用 |
| D | 0.90 MP / 10 步 / 无 LoRA | 1152×768 | 同上批 | 与 C 差距小于耗时差；上限建议 0.78–0.8 MP |
| E | 0.50 MP / 8 步 / `krea2_manga_colorize_fix` 0.7 | 864×576 | 40.5s（单图批） | 色调偏青灰、对比变柔，不符合 v9.3 明亮宝石色目标 → 不用 |
| F | 0.50 MP / 8 步 / `krea2_anime_v4nsoul` 0.55 + 触发词 | 864×576 | 54.6s（单图批） | 发束更锐、动画感更强；比无 LoRA 慢 ~18%，暂不全局启用（可作风格包备选） |

结论（写入 `work.json` 默认档）：
- 普通格 `panel_megapixels 0.54 / panel_steps 8 / 2 候选`；Hero 格 `hero_megapixels 0.78 / hero_steps 9 / 3 候选`；小格 `small_megapixels 0.42 / small_steps 7 / 2 候选`。
- `panel_mode: t2i` 无 LoRA 为默认；`use_refs`/`appearance_override` 能力保留。
- 自动分档规则：`panel.quality` 显式指定优先；否则 `share ≥ 0.24 → hero`，`≤ 0.075 → small`，其余 normal。

A/B 产物：`D:\Datum\TEMPDIR\opencode\forge_tests\v10_ab\p01_01_ab_sheet.jpg`。

## 2. MOSS-Image Edit 局部修复验证

- 图：`works/oneshot_lost/panels/p05_01.png`（旧 v9.3 木屋摊位，墙上有两张带伪文字的纸签、手中有小纸条）。
- 指令：*Remove all writing and lettering from the two vertical paper signs on the wooden wall of the stall and from the small paper tag in the girl's hand. Make them completely blank plain paper with no letters or marks. Keep the stall, the girl, her pose, the umbrellas, the rain and the background completely unchanged.*
- 参数：`Moss-Image-Edit` 格式、0.8 MP、30 步、CFG 4、euler/normal、seed 42（`tools/repair.py`）。
- 耗时：**136.5s**；结果：`D:\Datum\TEMPDIR\opencode\forge_tests\v10_repair\p05_01_fix.png`。
- 结论：两张纸签的伪文字被完全移除，木板变干净，人物姿势/服装/雨夜/伞/背景保持；**修复回路成立**（代价约 2 分钟/张，按需用于去伪文字、去多余人物、修手/表情、纠角色）。
- 图模型实现：`pipeline/comfy.py: moss_edit` 已按 ComfyUI 模板 `image_moss_image_edit.json` 重写（MOSS-SFT + edit LoRA + SkipLayerGuidanceDiTSimple + 双 TextEncodeMOSSImageEdit + euler/normal 30 步）。

## 3. YOLO 气泡/文字门禁验证

- `tools/scan_text.py`（MangaShot `comic-speech-bubble-detector.pt`：`text_bubble`/`text_free`，可接 MangaOCR 取证）：
  - 旧 oneshot 58 张终选面板扫描 → 仅 1 个 flag（`p02_04` `text_bubble` 0.472，待复核是否误报）。
  - 干净面板 0 命中；已拼字成页可稳定检出气泡（p01.png 检出 4 个）。
- 结论：作为「raw 面板零生成气泡/文字块」硬门禁可用。
