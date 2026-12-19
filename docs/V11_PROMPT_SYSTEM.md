# V11 提示词编撰系统（2026-12-19）

> 范围：**只改提示词编撰方式**。故事文本、分镜/版式、写植、工具链、模型与生成参数保持 v10 不变；`work.json` 设置 `prompt_version: "v11"` 时启用，未设置时仍走 v10 原逻辑（完全兼容旧作复现）。

## 1. 蓝本与依据

- **直接蓝本**：2026-12-19 `anime_portrait_bg_words` 背景词实验（私有仓库 `manga-forge-pixiv/persona/experiments/anime_portrait_bg_words/`）：
  - 在 s6711 原 prompt 后追加 1–128 个背景词，人物保持稳定、没有明显 AI 感；
  - 256–512 词场景变丰富但人物仍可辨；
  - 1024 词加压版加入四名角色、镜头控制与无字/单场景约束后，成为完成度很高的完整场景；
  - 由此确认：**以完整自然语言句写「角色锚点 → 动作/调度 → 场景 → 光 → 镜头 → 构图 → 统一媒材风格 → 人数/无字/单场景护栏」**，比 v10 的「Style 标签开头 + 冒号字段堆叠」更接近有效观感。
- **官方资料**（同实验目录 `official_research.md`）：Krea 2 官方推荐自然语言、长而详细；先锁定统一媒介/风格，空间锚点明确，光与材质写成物理事实，不堆 `masterpiece, 8k` 类 quality stack。

## 2. v10 → v11 编撰差异

| 项目 | v10 | v11 |
|---|---|---|
| 开头 | `Style: …` 标签串 + `shot, angle.` | `Wide anime scene illustration of …` / `Close-up anime portrait of …` 自然语言句，直接接完整角色外貌锚点 |
| 角色外貌 | `Characters: ルイ (Rui): ... \| ...` 字段 | 放进开篇从句，与 s6711 的「角色+服饰+标志物」写法一致 |
| 镜头/构图 | `Composition:` 字段 + `Camera:` | 纯句：`The camera sits at eye level.` / `The camera looks up from a low angle.` |
| 风格 | 多段标签（style_prompt + detail_boost） | 末尾**一句**统一媒材/风格句（`v11_style_prompt` 可配，默认 `detailed digital painting … modern cinematic anime style`） |
| 气泡留白 | `bubble_composition_hint` 要求 “Leave clean negative space … for a later speech balloon” | **默认不再要求**给气泡留负空间（v10 已确认该提示会诱导模型烘焙空白气球）；气泡由 `name.json` 写植后期加入 |
| 人数/无字/单场景 | 分散字段 + detail_boost | 句尾明确护栏：`Exactly N people … only X. No other people, no second figure and no duplicate person.` + `All signs … blank … no readable text or lettering.` + `Single scene, no panel border, no text, no letters, no speech bubbles, no empty balloons, no watermark.` |
| 空间锚点 | 依赖 composition 字段 | 保留 `composition`，但并入连续句，前后用左右/前景/背景/窗外等 grounded phrasing |

未改：`negative`、质量分档（normal 2 / hero 3 候选，0.5MP/0.78MP，8/9 步等）、T2I/参考图通道、seed 方案、抽取/写植/HD/成页工具。

## 3. 实现

- `pipeline/prompt_v11.py`：`build_v11_panel_prompt(panel, cast, work)`，纯函数；不引入额外依赖。
- `pipeline/generate.py`：
  - `build_panel_prompt()` 在 `work.prompt_version == "v11"` 时调用 v11 编译器；
  - 生成记录 / `panels/prompts/<pid>.txt` 头部追加 `prompt_version=` 便于审计。
- `work.json` 可选字段：
  - `prompt_version: "v11"`
  - `v11_style_prompt`：统一媒材/风格句（作品级）
  - `v11_default_lighting`：面板未写 `lighting` 时兜底

## 4. 首个应用：`works/serial_phone_ch2`

- 14 页 / 63 格 / 74 气泡（连载《明日のわたしへ》第 2 话「昨日のカイト」）。
- 全部 panel 使用 v11 编译提示词，T2I 模式（`panel_mode: t2i`），Hero 面板 3 候选、其余 2 候选；沿用 v10 的候选对比、评分、写植、HD 2×、成页、封面与 PDF 流程。

## 5. 首次实产结果（2026-12-19）

- **产出**：`works/serial_phone_ch2/` 全流程完成——63/63 终选 + HD 2×、28 张日/中成页、2 封面、书籍页、2 PDF（各 18 页）、QA 联系表与 `REVIEW.md`。
- **质量门**：`pipeline.qa --work works\serial_phone_ch2` → `errors: 0 / warnings: 0`；`tools\audit_panels.py --work works\serial_phone_ch2 --no-text` → `audited 63 images: text=0 small=0 blur=0 dups=0`；人工逐页目检无硬伤；7 维均分 **8.91**（发布线 8.5，第1话 v10 基线 9.03）。
- **提示词表现**：
  - 自然语言锚点完整写入后，海斗（灰棕乱发小马尾/银耳机/藏青白条外套）、瑠衣（黑鲍伯/红回形针/琥珀眼/青绿开衫）、「昨日の海斗」（同貌无耳机湿透）在卧室、课室、走廊、雨夜屋顶、星空、晨光街道六种场景切换中保持可辨。
  - 连续句场景描述让雨窗、霓虹水洼、暖灯/冷屏光比 v10 更稳地同时出现，单格「环境+人物动作+光」完成度提升；未再出现空白烘焙气球。
  - 人数护栏对单人/双人格有效（p14_01 仍有一次重复人物候选，被淘汰改用单人 c1），但**三人同框（海斗+瑠衣+昨日の海斗）与「残影渐隐」**仍是最难项：`p10_04` 首轮多次生成三名实体，需重抽 4 候选并保留「两名实体 + 半透明光形」才过关。
  - 负面清单保持 v10 原样；`detail_boost`/气泡留白提示已由 v11 自然语言护栏取代（未观察到质量回退）。
- **结论**：v11 可作为后续连载默认提示词路径（`prompt_version: "v11"`）；v10 路径保留不动，可复现旧作。三人以上或非实体/渐隐概念仍需预留重抽预算与人工逐格候选对比。

## 6. 第二个应用：`works/serial_phone_ch3`（2026-12-20 完成）

- **产出**：8 页 / 37 格 / 46 气泡，标题《明日のわたしへ》第3話「明日を選ぶ日」。37/37 终选 + HD 2×、16 张日/中成页、2 封面（c0 近景双人星空）、书籍页、2 PDF（各 12 页）、QA 联系表与 `REVIEW.md`（均分 **8.97**）。
- **质量门**：`pipeline.qa --work works\serial_phone_ch3` → `errors: 0 / warnings: 0`；`audit_panels --no-text` → `audited 37 images: text=0 small=0 blur=0 dups=0`；`scan_text --work works\serial_phone_ch3 --pages` 16 张仅 `text_bubble`（预期写植文字），无烘焙文字；`upscale_batch` 37 格 125.2s 0 失败；`assemble_all --edition both` failures=0。
- **v11 表现**：
  - 37 格首批 74 张 + 重抽 9 张（`p03_03`/`p05_02`/`p06_01`/`p07_03`）。自然语言提示词对「低头看手机 vs 举到耳边」「围栏弯折可见」「护住动作＋倾斜围栏」「手机位于下缘」等构图修正响应稳定，重抽 1 轮即通过。
  - 雨夜霓虹→闪电风暴→云隙破光→雨停银河的跨页色调过渡由场景句＋每格 `lighting` 直接驱动，8 页中 3 个 Hero 大格（p01 卧室、p06 倒塌闪避、p07 星空并坐）一次候选到位或重抽后定选。
  - 7 格特写 digital 屏幕仍只生成抽象 UI 色块，文字由写植层 overlay 完整呈现；手→手机的握持关系在 `p05_01`/`p05_05`/`p06_04`/`p08_02` 等细节格稳定。
  - 遗留（已记入 REVIEW）：`p06_01` 倒塌呈现为「护住＋倾斜围栏＋风暴破光」而非整面平拍落地；后段星空格红手机仍有轻辉光；`p08_05` 框体略压左刘海边缘。

## 7. 非动画媒材扩展（向后兼容，2026-12-20）

为 `digital_painting`、`painterly`、`gouache`、`oil` 等非动画媒材作品，`pipeline/prompt_v11.py` 增加两项**可选**能力；未设置时输出与上面 ch2/ch3 完全一致（`regress_v11_ch3.py` 对 37 格逐字比对 mismatch=0）：

1. **`work.json.v11_shot_leads`**：按镜头覆盖开篇 lead 句，如
   `{"close": "Expressive digital painting close-up portrait of {who}", "wide": "A warm storybook painting of {who}"}`。
   `{who}` 替换为角色锚点（单人 / `A; and B`）；不含 `{who}` 时沿用旧式 `<lead> of <anchor>`；未列出的镜头沿用动画默认。
2. **物种感知人数护栏**：`cast.json` 角色可写 `"species": "dog"`（默认 human）、`"species_label": "small white dog"`、`"name": "Shiro"`。
   含动物的格子自动编译为联合句，如 `Exactly one person (only Mio) and one small white dog (only Shiro) appear in the frame. No other people or animals appear, no extra figures and no duplicates.`；纯人物格保持原句不变。
3. 风格句仍由 `work.json.v11_style_prompt` 作品级统一，遵循参考提示词规律：**先定单一媒材/画法，再写物理质感/笔触、限色调色板、明确光源、简化/减法，不堆 quality 标签**。
