# 方法论：人类漫画制作 × AI 单格作画

本文把人类漫画课程/教程的原则与 2026 年 AI 漫画制作的实践经验，映射到 `manga-forge` 的具体机制。
完整参考统计与教程摘录见 [`REFERENCE_ANALYSIS.md`](REFERENCE_ANALYSIS.md)。

## 1. 人类漫画制作的核心不是“画”，是“演出”

| 原则 | 来源 | 在本项目中的落地 |
|---|---|---|
| 先定“这一页让读者记住的一件事”，把它画成最大格（25%–45%），其余信息进小格 | copainter コマ割り指南 | `qa.py` 每页主格面积校验；模板全部带主格 |
| 每页平均 5–6 格，上限 7–8 格 | copainter / 小学馆新人赏 / ShareWis | ネーム校验；模板集 2–7 格 |
| 同层竖沟窄、层间横沟宽；层间竖沟错开形成 T 字接缝 | copainter / LitMemo / ShareWis | `layout.py`：`GUTTER_X=22`，`GUTTER_Y=42`，各层 cols 比例故意错开 |
| 阅读顺序右上→左下；读向不能分叉 | copainter / 小学馆 | 模板只写左→右列宽，程序按层反转成 RTL |
| 格子大小 = 重要度 × 停留时间 | ShareWis | 每页主格 + 高潮页减格（P9/P13 只用 4–5 格且大格） |
| 新场景先给 wide 交代位置 | LitMemo | `qa.py` 场景切换首格必须 wide/establishing |
| 对话保持 180° 轴线；首句气泡在右上 | LitMemo / ShareWis | `cast_axis` + `action` 明写左右站位；气泡 `pos`/`tail` 显式指定 |
| 连续 3 格不得同景别；每页至少一个特写/反应 | LitMemo | `qa.py` 连续同景别校验；指标 `close_reaction_ratio` |
| 翻页钩子：左页左下留问题，翻页后右上给答案 | LitMemo / コマ割り7つのコツ | 每页 `page_turn` 字段；故事页尾均埋钩子（第 1 页纸牌→第 2 页小屋……） |
| 高潮靠减格 + 大格 + 安静，不是堆信息 | copainter | P8/P9/P12/P13 的版式与镜头设计 |
| 拟声词、旁白、对话是画面构成的一部分 | 经典漫画通识 | 程序写植：SFX 逐字抖动/描边；旁白框白底/黑底；不交给模型 |

## 2. AI 漫画制作的现实边界（2026 经验）

- **AI 适合**：单格画面、背景、质感、线稿风格；**不适合**：故事结构、ネーム、整页排版、可读文字。
  - copainter「AI漫画の作り方【2026年版】」：4 页短篇是合理首个目标；ネーム与写植由人做；角色先准备基准图+三面图+表情差分。
  - LitMemo「AI漫画の作り方」：每格至少写清 **镜头（景别+角度）/ 角色与动作（朝向）/ 背景（地点/时间/光源）/ 台词（独立栏）**；多视图设定图不要整张喂，容易画成多人/串视图；先构图→线稿→完成；不满意先换参考/调强度/局部修，再重抽。
  - CaptainsMeta：一致性是持续劳动，每格多候选挑选；拼页与节奏由人/程序控制。
  - Mangaka.app：角色 Profile JSON + 锚点图 + 每格校验，避免角度/表情/服装漂移。
- 本项目的对应：
  - `name.json` 的四要素强制字段；
  - `cast.json` 分开 `appearance`（作画）与 `personality`（故事）；
  - 每个角色先出**干净单人白底设定图** + 1–2 张锚点，**每格最多 3 张参考**（角色表优先，其次场景，再补锚点）；
  - 每格 prompt 明确 `Picture N` 的用途：“只作角色设计参考，不要抄站姿/构图/白底”；
  - 文字完全独立成层，`bubbles.text_jp/text_zh` 分别写植。

## 3. 为什么选 Krea2 Turbo 参考条件路线

- 6 GB 显存实测（`D:\Datum\TEMPDIR\opencode\forge_tests\`）：
  - Krea2 Turbo int8 文生图 1024×1536、10 步、CFG 1.0、euler/beta：约 60–75 秒/张（含装载）。
  - Krea2 Turbo + `krea2_style_reference.safetensors` + `TextEncodeQwenImageEditPlus`（1 张角色设定参考）+ `FluxKontextMultiReferenceLatentMethod(index_timestep_zero)` + `ModelSamplingFlux(1.15, 0.5)` + CFGGuider cfg=1 + 8 步 euler/simple：约 110 秒（含切换）；输出为完整黑白漫画分镜，镜头/构图可随 prompt 改变，同一角色保持可辨识。
- 备选 MOSS-Image Edit（SFT + edit LoRA，`Moss-Image-Edit` 格式）：设计为“保持构图只改表情/视角”的局部修正；GPU 暂停前一次测试未完成，保留为修正路线。
- 生成尺寸：按版式格子的宽高比自动取 32 倍数、约 1 MP（如 1216×832、1120×896、1024×992、864×1248 等），拼页时按 `crop` 焦点 `ImageOps.fit` 裁切。
- 不采用“整页一次生成”：版式不可控、文字乱码、无法保证格数与阅读顺序。

## 4. 角色一致性策略（分层）

1. **设计层**：每个角色有轮廓标志（奈穗=短黑发+红发卡+白衬衫红领结；宗太=锅盖头+超大帽子+条纹 T；托比=乌鸦头+制服帽+单片圆眼镜；阳菜=短黑发+白丝带+水手服；莲=浅色乱发+细框眼镜+米色开衫；椎名=长黑发+细眼镜+深色开衫+手铃；被炉=黑猫白爪）。
2. **参考层**：`refs/<id>_sheet.png` 必选；`_a1/_a2` 表情锚点按预算加入；场景 `loc_<id>.png` 只在预算允许时加入。
3. **提示层**：每格都重复角色 `appearance`；`action` 写清左右站位与朝向；服装/道具每次复述。
4. **校验层**：生成后逐页看 `qa/panels_pXX.jpg`；发现换脸/换装/缺标志物，改 prompt 或重抽/局部编辑；`qa.py --panels` 检近重复。
5. **特殊处理**：回忆格加 `flashback: true`（生成提示自动加白色晕影与更柔和的氛围）；四格同一房间场景用固定 `refs/loc_room.png` 作第三参考。

## 5. 写植系统（`pipeline/lettering.py`）

- 字体（全部 OFL，位于 `fonts/`）：
  - 日文对白：ZenAntique（故事）/ ZenMaruGothic Bold（四格）；SFX：YujiSyuku（故事）/ MochiyPopOne（四格）。
  - 中文对白：LXGW WenKai；SFX：MaShanZheng（故事）/ ZCOOLKuaiLe（四格）。
  - 备用：NotoSerifJP/SC VF。
- 日语竖排：逐字居中排列；`「」『』（）【】ー—…～` 顺时针旋转 90°；`、。` 右上位移；小假名右上偏移；`！？` 微微右移；ASCII 短数字直排、长串侧转；列右→左，自动避头尾（行首不出现句读）。
- 中文横排：整行排版保留数字/拉丁字母自然字距；标点避头尾；按目标宽高比自适应换行。
- 气泡：`speech`（椭圆+尖尾）、`shout`（尖刺星形+尖尾）、`thought`（云朵+小圆尾）、`whisper`（虚线椭圆）、`small`（小号+粗体感）、`box`（圆角矩形）、`narration`（矩形白底/黑底旁白）。
- 形状合成：先构造并集 mask，再膨胀描边（`MaxFilter`），白色填充；保证气泡与尾巴连接处无内线。
- 自适应：按可用宽高与文字长度选择字号与每列/每行字数，使气泡在横格/竖格中都保持合适椭圆；放不下先缩字号，再放宽到 1.45×面板预算，最后最小 9px。
- SFX：逐字随机旋转 ±10°、缩放 0.92–1.08、轻微位移；黑字白边或白字黑边；日语版默认竖排、中文版横排（可 `vertical` 覆盖）。

## 6. QA 门禁

- `pipeline.qa`（文字阶段）：零 errors；检查格数/版式匹配、必填字段、台词双语、长气泡、连续同景别、场景首格、主格占比、max/mean、翻页钩子。
- `pipeline.qa --panels`：缺图、过小（<512）、dHash 近重复（汉明距离 ≤3）。
- `tools/contact_sheets.py`：每页分镜总览 + 候选对比 + 全页缩略图。
- 人工审图：按 [`RUBRIC.md`](RUBRIC.md) 逐页打分；任一核心项 ≤7 返工。
- `tools/analyze_panels.py` 也可反过来量测自己成品页的格子统计，与经典参考对比（主格占比、每页格数等）。

## 7. 来源清单

**人类漫画课程/教程**
- copainter「漫画のコマ割りの基本と型集」<https://blog.copainter.ai/manga-koma-wari-guide/>
- copainter「漫画のネームとは？作り方の手順」<https://blog.copainter.ai/manga-name-guide/>
- LitMemo「How to Storyboard a Manga」<https://litmemo.com/en/blog/manga-storyboard-guide>
- ShareWis「漫画のコマ割りのコツ」<https://press.share-wis.com/manga-panel-layout-tips/>
- BunCho「漫画 ネーム 作り方」<https://bun-cho.work/media/manga-name-howto>
- 漫画コマ割り7つのコツ <https://comic.smiles55.jp/guide/10512/>
- Clip Studio「Pro Artist's Guide to Comic & Manga Layouts, Paneling, Flow」<https://www.clipstudio.net/how-to-draw/archives/160963>
- MediBang「初心者マンガ講座06 コマ割り・画面作り」<https://medibangpaint.com/use/2021/09/mangatutorialforbeginners06/>

**AI 漫画制作（2026）**
- copainter「AI漫画の作り方【2026年版】」<https://blog.copainter.ai/how-to-make-manga/>
- LitMemo「AI漫画の作り方」<https://litmemo.com/ja/blog/ai-manga-workflow>
- Mangaka.app「Consistent Manga Characters Across Panels: AI Workflow (2026)」<https://www.mangaka.app/blogs/consistent-manga-characters-across-panels-ai-workflow-2026>
- CaptainsMeta「AI Comic and Manga Creation: From Panels to Pages」<https://captainsmeta.com/articles/ai-image-mastery/ai-comic-manga/>

**官方模型文档**
- ComfyUI「Krea 2 in ComfyUI」<https://docs.comfy.org/tutorials/image/krea/krea-2>
- ComfyUI「MOSS-Image in ComfyUI: Text-to-Image, Edit, and Layout Workflows」<https://docs.comfy.org/tutorials/image/moss-image/moss-image>

**参考漫画（内部研究）**：见 `references/README.md` 与 `docs/REFERENCE_ANALYSIS.md`。
