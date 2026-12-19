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

## 8. 非动画媒材实产 A：`works/himari_sketchbook`（2026-12-20 完成）

- **作品**：《ひまわりの余白 / 向日葵的留白》，8 页 / 32 格 / 36 气泡，群像短篇（Himari 17 岁 + Koharu 6 岁），`panel_mode: t2i`，无参考图；媒材为**表现力数码绘画（expressive digital painting）**：天蓝 / 奶油黄 / 米白 / 桃色 / 珊瑚红限色调色板，先写单一媒材与物理笔触，再写光与减法。
- **产出**：32/32 终选 + HD 2×（339.9s，0 失败）、16 张日/中成页、2 封面（c0）、书籍页、2 PDF（各 12 页）、QA 联系表与 `REVIEW.md`（7 页评分 8.9–9.1，均分 **8.97**）。
- **质量门**：`pipeline.qa` → errors 0 / warnings 0；`audit_panels --no-text` → `text=0 small=0 blur=0 dups=0`；`scan_text --pages` 16 张仅 `text_bubble`；`assemble_all` failures=0 / warnings=0。
- **首轮与重抽**：首轮 72 张（8 Hero×3 + 24 普通×2）+ 2 封面，重抽 3 格共 9 张：`p02_02`（空白画纸太小 → 改写「画纸占据画面大部」后过关）、`p04_01` Hero（海报被画成垂下 → 改为高举如帆）、`p07_03`（首轮重抽仍出现两个 Koharu → 第二轮改成单人 `close` 构图、画纸举在脸旁）。共 83 条生成记录。
- **写植与目检**：成页后集中调整 14 格气泡位置/尾尖/字号并重建；`p03_01`/`p07_01` 因 `t4_big_left_3` 列表首格非视觉主体格，按 QA 规则在次格标 `establishing: true` 并在 REVIEW 记录。已知次要问题：`p04_01` 双脚仍着地（非完全离地）、`p02_03` 气泡遮住部分灯塔、市集摊位色块较简化。
- **结论**：非动画媒材下 v11 自然语言提示词可稳定控制「单一媒材 + 限色调色板 + 明确光源」；重抽平均 1–2 轮内解决，无需改动 v10/旧作路径。

## 9. 非动画媒材实产 B：`works/big_tree_day`（2026-12-20 完成）

- **作品**：《おおきな木のした / 大树下面》，8 页 / 32 格 / 32 气泡，儿童绘本短篇（Toto 与小狗 Shiro；首个使用 **物种感知人数护栏** 的实产：Toto+Shiro 同框自动编译为「one person and one small white dog」）；媒材为**温暖童趣的厚涂绘本／点彩派（stippled painterly storybook）**，天蓝／黄油黄／奶油／桃橙／珊瑚红。
- **质量门**：`pipeline.qa` 0/0；`audit_panels --no-text` 32 图 `text=0 small=0 blur=0 dups=0`；`scan_text --pages` 16 张仅 `text_bubble`；HD 32/32（405.6s 含排队，0 失败）；`assemble_all` failures=0、warnings=0；均分 **9.04**（8 维，四作最高）。
- **重抽（5 格 13 张）**：`p02_02` 多个鸟巢 → 强制「整棵树只有一个空巢、一根蓝羽毛」；`p06_04` 两人睁眼未睡 → 强制「仰躺闭眼、Shiro 蜷缩闭眼、唯一草帽」；`p07_01`/`p07_02`/`p08_04` 均出现**草帽分身**（两顶帽或帽子仍在光头上）→ 反复写「bareheaded / no hat on his head / only one straw hat in the scene / 帽子已在风中或放在地上」，重抽后全部消除；脱帽后模型给 Toto 保留珊瑚红发带，跨格一致，保留为造型。
- **写植**：4 格调位（`p07_01` 喊叫尾由草帽改指 Toto 嘴；`p07_02` 气泡移至右上指向 Shiro；`p08_02` 尾尖落到 Shiro 鼻口；`p08_03` 尾尖由帽冠改指帽檐小蓝鸟）。经验：**当一个道具是全场焦点时，气泡尾尖极易被吸到道具上而不是说话人/动物**，需要按归一化坐标显式改指。
- **动感经验**：追逐与发现采用「全页低机位对角动势＋前景腾跃小狗＋草帽悬空」的镜头句，配 `p06_04` 午睡/`p08_04` 背影两处静态蓄势与收束，形成动—静呼吸；绘本媒材的「点彩笔触 + 圆润造型 + 斜切草坡」自然带来动感。

## 10. 非动画媒材实产 C：`works/alpine_letter_gouache`（2026-12-20 完成）

- **作品**：《雪の峠の郵便屋さん / 雪岭上的邮差》，8 页 / 32 格 / 33 气泡，抒情短篇（邮差 Yuki 与独居老人 Goro）；媒材为**不透明水粉 gouache**：平涂哑光色块、干笔硬边、赭橙／冷蓝互补限色。
- **质量门**：`pipeline.qa` 0/0；`audit_panels --no-text` 32 图 0/0/0/0；`scan_text --pages` 16 张仅 `text_bubble`；HD 32/32（246.3s，0 失败）＋ `p07_01` 重抽后补 1 格 HD；均分 **9.00**。
- **重抽（2 格 6 张）**：`p03_04` 首轮出现「剖屋顶外层视图」或「闭合未拆信封」→ 改写为「室内视角、双手捧已摊开的信纸、瞪眼张口惊讶、信纸只有抽象墨线、室内无雪」；`p07_01` 首轮 3 个候选全部出现**两个 Goro**（走在大 Yuki 身旁＋门洞里再一个）→ 改写「全画面只有两个人；老人只是远处门洞里的一个很小人影，没人走在 Yuki 身旁」，重抽 3 候选全部干净。
- **写植/QA**：5 格调整（`p04_04` 原气泡盖住 Goro 头部且尾尖指向 Yuki → 移到右上并指向 Goro；`p05_01`/`p06_04` 长尾分别从桌面/ Yuki 帽顶改指 Goro；`p07_04` 尾尖落到 Yuki 嘴边；`p04_01` 信纸引文 `box` 补尾尖消除 QA 警告）；`page_role` 全部改为集内词。
- **动感经验**：安静水粉篇的动势靠「斜向脚印、逆风压帽、长影、提灯走向、热茶蒸汽、推椅抓壶」等小动作与光向串联；但本作 close+detail 占比高（19/32），对坐/半身静态格偏多，第 8 维 8.9。

## 11. 非动画媒材实产 D：`works/oil_lamp_keeper`（2026-12-20 完成）

- **作品**：《最後の灯 / 最后一盏灯》，6 页 / 24 格 / 24 气泡，灯火传承短篇（老守灯人 Soubei、旅画师 Aki、孙女 Hana 仅终页段出场）；媒材为**明暗对照法古典油画 chiaroscuro oil**：单一左上暖光、背景近黑釉染、肌肤厚涂笔触、赭石／熟褐／铅白。
- **质量门**：`pipeline.qa` 0/0；`audit_panels --no-text` 24 图 0/0/0/0；`scan_text --pages` 12 张仅 `text_bubble`；HD 24/24（103.9s，0 失败）；均分 **8.99**；24 格成页后**零二次气泡调位**。
- **重抽**：
  - `p01_03`：首轮两候选火焰烧在玻璃罩外（侧灯芯硬伤）→ 改写「唯一火焰在玻璃罩内燃烧、无第二火焰/侧灯芯」过关。
  - `p03_04`：首轮三候选只有透镜棱镜特写、无海无光束 → 改写「左侧透镜射出宽大金色扇形光，越过夜海照向远处港镇灯火与屋顶」重抽，c1 光束/窗棂/港镇倒影完整。
  - `p05_04`：首轮睁眼、火焰仍高 → 用「眼睛轻轻闭上、安详感恩、头微低、余烬微弱」重抽，c0 闭眼捧灯过关。
  - `p06_03`：首轮两候选变成金卷发幼童 → 写「七岁女学生、深棕发压在小针织帽下、鬓角几缕深色发丝」重抽过关。
  - `p03_01`（**失败案例/叙事让步**）：6 轮 14 张（三人重复 Aki 硬伤 ×1 轮、单人端坐睁眼 ×2 轮、低头闭眼 ×1 轮、侧脸后仰闭眼 ×1 轮）模型始终拒绝画「闭眼打盹」，最终取侧坐望透镜的静夜侧脸，`page_role` 改 `quiet`、`p03_03` emotion 改 `quiet awe`，在 REVIEW 明示。**结论：模型对「丑角/闭眼睡觉」在该场景强烈偏向正面肖像；如再遇同类节拍，改用背影/手部/道具间接表现或改叙，不无限重抽。**
- **动感经验**：静物/肖像媒材靠「光束方向」与「手部动作」建立连续动势：`p03_04` 金色光束 → `p04_04` 冷白新灯 → `p05_01` 塔下灯河 → `p05_04` 拧灭灯芯 → `p06_02` 大手交小手 → `p06_04` 冷白塔光与暖窗对望；静态肖像占比高，第 8 维 8.9。

## 12. 新维度「画面动感与镜头承接」与下一部作品要求（2026-12-20 起）

用户指出：漫画是以视觉为导向的阅读载体，**画面的动感**与**单个镜头内容的承接性**至关重要，且须按体裁区分——偏安静的漫画画面应「灵动而非冲动」。据此：

1. `docs/RUBRIC.md` 起改为 **8 维评分**，新增第 8 维「画面动感与镜头承接」；A–D 四作已补评（A 8.98 / B 9.04 / C 9.00 / D 8.99）。
2. 后续作品在 v11 提示词与 `name.json` 层面显式加强：
   - 每格 `action` 写入**可见的物理动作与方向**（谁朝哪边倾身、伸哪只手、衣摆/围巾/头发/烟/雪往哪边动），避免「坐着/看着/微笑」式摆拍；
   - 相邻格之间设计**视线接力、道具交接、光向/运动方向延续**（例：上一格举灯→下一格灯光照亮对方半张脸→再下一格影子拉长）；
   - 每页至少一格中景/全景动作调度（低机位、斜切、前景遮挡、动势线），不连续堆叠端坐半身；安静段落用「小动作＋环境动势（风/雪/蒸汽/灯焰/衣角）」保持灵动；
   - 成页目检新增检查表项（见 RUBRIC 逐页清单）：动作是否跨页承接、是否连续站桩、动势方向是否自相矛盾；
   - 评分时按体裁校准：安静篇不要求爆炸式动感，但「灵动而非冲动」；动作篇要求方向清晰、不混乱。
3. 下一部作品（E）将按上述要求从分镜阶段就把「动作方向 / 镜头承接」写进 builder 与提示词，并把该维度作为硬性自检项。
