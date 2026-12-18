# 迭代记录（ITERATION LOG）

## v0（前作：manga-localization-kit/examples/synthetic）

- 做法：Krea2 文生图 30 张 1024×1536 插画 → PIL 固定网格拼页 + 气泡 + 台词；五本样书（A–E）。
- 结果：画面 6.5–7 分；**作为漫画 3–4 分**：固定 2–3 等分网格、同一立绘/构图多页复用、没有文字ネーム、没有镜头语言、没有翻页钩子、角色每页不同、每本都像“带对话框的插画集”。
- 结论：**路线错误，不是参数问题**。重新建立流程。

## v1 调研与可行性验证（2026-12-15，GPU 已暂停前完成）

1. 下载并分析经典漫画（仅内部参考，不入库）：
   - 哆啦A梦 4 话官方试读（90 页）、名侦探柯南第 1 话（36 页）、银魂第 1 话（55 页）、おそ松さん第 1 话（26 页）、四格样本（10 页）、本地十三机兵官方选集 EPUB（137 页）。
   - `tools/analyze_panels.py` 统计：主流每页 4–7 格、主格 20–45%、主格/平均 ~1.7–3.1、2–4 层；四格 8–9 格/页（两条）。
2. 教程研究：copainter / LitMemo / ShareWis / BunCho / 小学馆系教程；AI 漫画：copainter 2026、LitMemo、Mangaka.app、CaptainsMeta。结论写入 `docs/METHODOLOGY.md`、`docs/REFERENCE_ANALYSIS.md`。
3. 技术验证（Krea2 Turbo + `krea2_style_reference` + `TextEncodeQwenImageEditPlus`）：
   - 生成 B&W 角色设定图 1024×1536（10 步，74 s）；用其作参考生成 1024×1536 漫画分镜（8 步，110 s，含切换）。
   - 结果：角色可辨识（短黑发+水手服），构图/角度随 prompt 改变（低角度教室斜构图），黑白墨线+网点质感成立；证明“单格参考条件生成 + 程序拼页”路线可行。
4. 输出：项目骨架、流水线代码、3 部作品文字ネーム、占位拼页与写植测试。

## v2 流程搭建（CPU，已完成）

- 代码：`pipeline/{comfy,layout,lettering,assemble,generate,qa}.py`、`tools/{pick,contact_sheets,make_covers,build_pdf,analyze_panels}.py`。
- 字体：ZenAntique、ZenMaruGothic Bold、YujiSyuku、MochiyPopOne、LXGW WenKai、MaShanZheng、ZCOOL KuaiLe、NotoSerifJP/SC VF（均 OFL）。
- 3 部作品文字ネーム + 占位版式 + 写植（JP 竖排 / ZH 横排）全部通过 `pipeline.qa`（0 errors / 0 warnings）：
  - 四格《床底下的面试》4 页 / 32 格（8 条）；
  - 短篇《妹妹的失物》12 页 / 58 格（4.83 格/页，主格均值 0.339，max/mean 1.95，特写+反应+局部 36%）；
  - 连载第 1 话《被擦掉的星期二》14 页 / 69 格（4.93 格/页，主格均值 0.329，max/mean 1.93，特写+反应+局部 42%）。
- 占位版式测试发现并修复：
  - JP 竖排气泡在横格中过窄过高 → 按面板宽高比自动选择每列字数并重新拟合椭圆；
  - 中文标点被拆到下一行行首（“嗷嗷 / 嗷！！”）→ 行尾标点后允许 2 字超调，保持标点贴前字；
  - 中文逐字渲染导致数字“40”字距过宽 → 整行排版保留自然字距；
  - 竖排中 ASCII 串（PR）改用 アピール 避免侧转字母难读。
- **GPU 暂停**（用户睡觉）：ComfyUI 8001 与 MOSS 测试进程已终止，`nvidia-smi` 0 MiB。

## v3 待执行（GPU 恢复后）

顺序：先四格（4 页，反馈最快）→ 短篇 → 连载；每部先 1 页 2 候选做风格/一致性校准，再批量。

1. 生成全部参考图：四格（Yui/Moko/Boss/room，5 张）、短篇（Naho/Souta/Tobi + 4 场景 + 3 锚点，约 15 张）、连载（Hina/Ren/Shiina/Kotatsu + 6 场景 + 3 锚点，约 16 张）；逐张审查，不合格重抽。
2. 四格 32 格 → 拼页 → 逐页评分；目标 ≥ 8.5，验证 4 格 gag 的第 4 格是否真的好笑。
3. 短篇 58 格（重点页 P1/P2/P5/P8/P9/P10/P12 2 候选）→ 拼页 → 评分/返工。
4. 连载 69 格（重点页 P1/P2/P6/P8/P9/P12/P13/P14 2 候选）→ 拼页 → 评分/返工。
5. 封面 3 张 + 叠字；PDF；更新 manifest/inventory；写本文件 v3 评分与结论；git 提交。

### 已知风险与预案

- 6 GB 显存：一次只跑一个任务；单张失败先重启 ComfyUI；必要时把 `panel_megapixels` 降到 0.85 或 `panel_steps` 7。
- 多参考（2–3 张）行为尚未实测：若画面被参考图“拉回站姿”，先减少到“角色表 + 场景”两张；仍不行则只保留角色表，背景靠 prompt + 场景参考仅给纯背景格。
- 四格/短篇的“一起同框”格容易人数/站位出错：这类格优先 2 候选，必要时把 `action` 改成更明确的左右描述。
- 连载的斜切/大格注意气泡压住关键脸：拼页后逐页微调 `pos/tail`。

## v2.1 全彩优先（2026-12-15 用户决定，GPU 恢复后执行）

- 用户指出：上色与不上色的生成时间近似，不应默认黑白；**黑白漫画评分 ×0.9**，彩色优先。已生成的黑白内容需改为全彩 prompt 重新生成，并**至少生成 2 张图对比淘汰**，直到彩色候选得分 > 原黑白得分 ×0.9。
- 调整：
  - 3 部作品的 `work.json` 全部改 `monochrome: false`、风格 prompt 改 full-color（四格=明亮粉彩；短篇=90 年代动画电影暖色；连载=电影感高对比彩色）；
  - `cast.json` 全部角色/场景参考改为全彩描述（发色/瞳色/服装配色/场景光色）；
  - `generate.py` 的参考图负面词改为 `monochrome, greyscale, black and white...`；
  - 每格分镜默认 `--candidates 2`，逐格看候选图（`qa/candidates/<id>.jpg`）择优；先做四格前 1 页对比校准，再批量。
- 已确认：全彩角色设定图（Yui）与表情锚点（Yui_a1）质量良好（干净单人白底、配色一致）。
- 参考漫画统计来自黑白经典，但版式/镜头/演出规则与色彩无关，继续沿用；本项目成品全部为全彩漫画（封面也是全彩）。

## v2.2 分辨率修复（2026-12-15）

- 发现：本机 ComfyUI 的 `EmptyFlux2LatentImage` 实际输出只有请求尺寸的 **1/2**（请求 1024×1536 → 512×768；请求 672×512 → 336×256）。上一版“1024×1536”样书实际是 512×768 放大，这是画面发软的原因之一。
- 修复：Krea2 T2I 改用 `EmptyLatentImage`，传入多少就输出多少；实测 672×512 请求 → 672×512 输出。
- 影响：四格全部 32 格重新按真实 672×512 生成（每格 2 候选），拼页不再放大 2×；短篇/连载也按真实面板尺寸生成。
- 这是“看起来很糊/像 AI 图”的结构性原因，优先于调 prompt。

## v3 首部全彩成品（2026-12-15）

- 四格《床底下的面试》完成：4 页 / 8 条 / 32 格，每格 2 候选对比淘汰；全彩角色参考（Yui/Moko/Boss/房间）先审后用。
- 评分：故事 8.2、ネーム 7.8、角色一致性 8.0、画面 8.4、写植 8.2、整体感 8.2、AI 痕迹 7.8，均分 **8.1**；无单项 ≤7。
- 色彩对照：黑白版按规则 ×0.9，假设 7.6 → 6.84；全彩 8.1 明显胜出，确认全彩路线。
- 修复：`EmptyFlux2LatentImage` 输出只有请求 1/2 → 改 `EmptyLatentImage`；`p01_06/p02_06/p04_02` 多出人类角色 → 单人 prompt 重生成；`p02_05` 气泡挡脸 → 移到左侧。
- 产物：`works/yonkoma_bed/pages/*.png`、`covers/cover_*.png`、`out/yonkoma_bed_*.pdf`、`REVIEW.md`。
- 收尾：四格完成后关闭 ComfyUI，GPU 0 MiB；短篇/连载未开始全彩参考，避免无人值守长时间占用 GPU。

## v4 气泡预留 + 非四格推进（2026-12-15 晚）

- 用户反馈：四格太生硬、画面粗糙（精细度远不如封面，应考虑高清生成再拼接）、气泡遮挡主要人物；应提前空出气泡位、逐格生成、格间有递进、格子大小不必固定。**四格暂不返工**，先推进另外两部，积累经验后再重做四格。
- 新增 `bubble_composition_hint()`：从 `name.json` 的已规划气泡位置反推负空间区域，写进生图 prompt；`detail_boost` 增强细节词；记录见 `docs/V4_FEEDBACK_AND_PROGRESS.md`。
- 6 GB 性能结论：动态 VRAM 在 ≥0.6 MP 时会退化成每步读盘（~30 s/it，390 MB/s），不可用；改用 `--lowvram --fp16-vae --disable-dynamic-vram --disable-pinned-memory --disable-nvml-pressure` 后 0.34–0.36 MP、6 步可跑（首两张 ~70–150 秒，后续 ~25–75 秒/张）。真正高清原生图需要 ≥12 GB 显存或后续 hires-fix/分块放大阶段。
- 完成两作 P1 全彩页（各 5 格 ×2 候选）：`works/oneshot_lost/pages/p01*.png`、`works/serial_tuesday/pages/p01*.png`；逐格选优与气泡避让结果见 `docs/V4_FEEDBACK_AND_PROGRESS.md`。
- 四格重做清单留档：Moko 双角/单只封面、高清分格/hires-fix、气泡负空间预留、去站桩化与格间递进。

## v5 质量提升（高清化 + 表情修正 + P2/P3；2026-12-16 凌晨）

- 提示词：情绪提前、角色锁定句、无角色 detail/insert 自动无人物、`style_override` 分镜级风格、负面词加 split screen/collage/inset/duplicate person。
- 高清化：Real-ESRGAN_x4plus_anime_6B 通过 ComfyUI `ImageUpscaleWithModel` 放大到 2×（`tools/upscale_panels.py`，6–11 秒/张）；`assemble` 自动优先用 `panels_hd/`。P1–P3 共 30 格全部 HD 重拼。
- `oneshot_lost`：P2（单只 Tobi 重生成、气泡避让）、P3（三人吃饭重生成；冰箱蜡笔画、Mom 台词气泡避让）完成；P1 的 p01_03/p01_04 用 `style_override` 夸张喜剧怒脸重生成成功（各 2 候选均愤怒，选 c0），重跑 HD 并重拼。
- `serial_tuesday`：P2（p02_03 分屏拼贴 → 单幅越肩 Ren 重生成；旁白/气泡避让）、P3（p03_05 分屏接缝/错误钟面 → 干净教室挂钟重生成 + 程序化 4:44 钟面覆盖 `tools/fix_clock.py`）完成。
- 成页：两作各 P1–P3 日/中 HD 成页；拼页 warnings 0。下一步 P4…。
- 详见 `docs/V5_QUALITY_PASS.md`。

## v6 质量推进（2026-12-16 20:53–22:05）

- 新增 `tools/upscale_batch.py`：单个 ComfyUI 提示词共享一个 Real-ESRGAN 模型批量放大全部缺失 HD 面板（16 格实际执行 36 秒；19 格含加载 121 秒）。
- 《妹妹的失物》P5/P6、连载 P5/P6 全部 HD 成页（日/中）。P5 多次返工：夜雨奔跑、拍桌怒吼（夸张怒脸 style_override）、纯账本特写（去掉两只 Tobi）、坚定瞪视；连载 p05_04 单背景重生成去掉上下分屏。
- P6_05 两轮四候选仍偏微笑，后改为“克制微怔/若有所失”并选 c1；仍不算落泪，记录为小瑕疵。
- 连载 P7 完成并 HD 重拼：p07_04（首轮拼接感→重排单场景）、p07_05（首轮明显分屏→重排单场景举空白名牌）。
- 未完成：《妹妹的失物》P7 p07_04（两候选均为三只手、返工被崩溃打断）；P8 p08_04（两候选均多出一个迷你 Souta、返工被崩溃打断）；连载 P8 p08_05（两候选均三个 Shiina、返工被崩溃打断）。坏图移入 `wip/rework/`，草稿页移入 `wip/`。
- 事故：环境重启导致 16:52–20:53 空档；ComfyUI 在 21:22 与 21:57 两次加载 Krea2 时 access violation 崩溃，均重启恢复。22:00 截止时剩余 P9+、封面、完整 PDF 与评分未做。
- 详见 `docs/V6_QUALITY_PASS.md`。

## v6.1 返工完成（2026-12-16 23:22）

- p07_04 两轮人物版仍多一只手且微笑 → 改成无人物“熊脸券”纯道具 insert，c1 干净；p08_04 v2 两候选均为单个幽灵 Souta 大特写，选 c1；serial p08_05 v3（仅两张脸、去掉屋顶/钟楼线索）两候选均无第三人，选 c1，并拆成两个气泡避开脸/眼镜。
- serial p08_02 / p08_04 长台词气泡移开说话人脸；两作 P7/P8 补齐 HD 并重拼日/中。
- 两作 P1–P8 全部 HD 成页完成；QA 0/0，PNG 全部可读。下一步 P9–P12 / P9–P14。

## v7 两作全页完成（2026-12-17 00:20–01:36）

- 完成并 HD 重拼《妹妹的失物》P9–P12（12/12 页）与《被擦掉的星期二》P9–P14（14/14 页），全部 58+69 格终选 2× HD；QA 0/0，PNG 全部可读。
- 主要返工：oneshot p09_02 分屏→连续场景→面部大特写（最终 c1 表情仍偏兴奋）；p09_03 去掉漂浮多余帽；serial P10 p10_02 去分屏肖像、p10_03 去背景第二个 Shiina（v3 纯两张脸极近特写+拆两气泡）、p10_04 去门边小 Hina；P13 p13_03 去前景半身重复人物（纯远景钟塔爆发+右下两个背影小人）。
- 所有长台词气泡重排/拆分，避免遮挡脸与关键道具；`--edition both` 重拼日/中。
- 封面生成刚启动即按用户要求暂停（只留下 1 张未比较的 ComfyUI 输出，未使用）；PDF 与正式评分待做。详细见 `docs/V7_COMPLETION.md`。

## v8–v9 画风升级（2026-12-17 18:10–22:50；22:00 截止，面板完成/成页待续）

- **触发**：用户反馈 v7 成页「画风太过 AI」→ 尝试 v8 Master Mangaka 手绘提示词 → 用户指出「不要过度偏向吉卜力风格，去 pixiv/civitai 借鉴高热度漫画，排出 Top20 做参数与提示词借鉴」。
- **调研**：`docs/STYLE_TOP20_BENCHMARK.md`：Pixiv 日/周/月漫画榜与热门标签 × Civitai 高下载画风 LoRA Top 10（Anime Lineart/Manga-like 209,957 dl；Fine Anime Screencap XL 65,041；MeMaXL Flat Anime Style 64,471；Flat Color 60,982；Ghibli style 仅 11,624 dl/690 赞）。结论：现代动画赛璐璐线稿/平涂/高饱和干净背景是主流，吉卜力非当下高热度方向。
- **改动**：`work.json` 两作 `style_prompt`/`negative`/风格覆盖重写为现代 Pixiv 动画漫画风（粗黑墨线+硬边平涂阴影+宝石亮色+锐利杏仁眼；去 cream paper/水彩/cozy 词）；`cast.json` 现代动画比例外貌；`name.json` 清理吉卜力倾向 override、修正 p02_01 旁白框、p04_05 加三人+空椅 overrides；`pipeline/comfy.py` `krea_t2i_batch` CLIP 移到 GPU（`device=default`）；`pipeline/generate.py` 支持 panel LoRA 触发词与精简模板（V4NSOUL 0.65 试片后因重挂载耗时翻倍 + oneshot 仍偏圆脸而全量关闭）；新增 `tools/assemble_all.py`。
- **面板结果**：oneshot 58/58（r23 P1–P6、r25/r27 P7–P12、r28 p04_05 返工 c1 三人+空椅）、serial 69/69（r28 P1–P7、r29 P8–P14）全部 v9.3 重生成、每格 2 候选对比后终选；`pipeline.qa` 两作 0 errors / 0 warnings。过程事故：内存被浏览器等占满时模型权重换页、单格拖到 45–90s，重启 ComfyUI 并释放内存后恢复 15–30s/图；宿主重启两次（r28 中断后补跑，r31 封面中止）；未再关闭用户应用。
- **评审**：两作 `REVIEW.md` 已写阶段性评分 8.33 / 8.37（基于终选格、候选对比与写植配置）。
- **未完成（22:00 截止）**：① 封面：V4NSOUL-LoRA 试片（偏柔/伪汉字）未采用，v9b 已改为无 LoRA 现代动画封面提示词（`cover_lora=false`）但未重新生成/选优/叠字；② HD 2×：旧 `panels_hd/` 已删除且未重跑 Real-ESRGAN；③ 最终成页：两作日/中 26 页未按 v9.3+HD 重拼（仅 oneshot 日文 p01–p05 有 v9.3 非 HD 预览，其余及中文页仍 v7）；④ QA contact sheets、PDF（`out/` 为空）未做。22:49 宿主重启后 ComfyUI 未再启动，GPU 空闲。
- **旧版说明**：v7 旧画风完整版不包含在本仓库当前发布内容中。详细过程见 `docs/V9_STYLE_UPGRADE.md`。

## v9.3 终版收尾（2026-12-18 凌晨）

- **HD 2×**：全 127 格（oneshot 58 + serial 69）Real-ESRGAN 放大完成（`tools/upscale_batch.py --force`，约 12 分钟）。
- **最终成页**：`tools/assemble_all.py --edition both --workers 4` 重拼 26 页 × 2 版（oneshot 12+12、serial 14+14），0 失败；日文版为 `pXX.png`、中文版为 `pXX_zh.png`。
- **QA**：`contact_sheets --pages` 生成两作日/中连页图并逐页目检通过；气泡、旁白位置正常，画面为 HD 清晰版。
- **封面**：两作各 2 候选对比，均选 c1（oneshot 青色霓虹特写、serial 夜樱蓝特写），`pick_cover` → `make_covers` 叠字；标题完整、无伪文字、人物完整。
- **PDF**：`build_pdf` 输出 oneshot 13 页、serial 15 页（含封面），日/中各一版，共 4 个。
- **评审**：两作 `REVIEW.md` 定为终版，保留 8.33 / 8.37（无单项 ≤7，无硬伤）；已知小瑕疵：道具伪文字纹理、p04_05 碗数偏多、背景路人通用脸。
- **产物策略**：HD 面板、成页、封面候选为大图，保持 gitignore / large-art 策略不入库；本轮仅提交文档与评审文本。

## 评分记录

（v9.3 终版见 `works/oneshot_lost/REVIEW.md` 8.33、`works/serial_tuesday/REVIEW.md` 8.37；四格 8.1 见 `works/yonkoma_bed/REVIEW.md`。）


## v10 终版：原位升级 + 四部全新全彩作品（2026-12-18，22:00 截止前收尾）

- **目标与成果**：原位升级 manga-forge 流水线（16 套新版式、写植 digital/shaky/anger/avoid、effects/overlay、生成分档 Hero 0.78MP/9 步/3 候选、no_bubble_hint、expected_people、text_guard 等；工具 scan_text/audit_panels/char_consistency/page_metrics/repair(MOSS)/ab_test/page_sheet/pick --note/make_book_pages/build_pdf/upscale_batch/contact_sheets）。产出 4 部全新全彩作品共 42 页 / 207 格，全部均分 ≥9.0，成果集中只保留 1 篇四格（yonkoma_summer），旧 v9.3 三作归档 works/_baseline_v93/。
- **四作终版**：yonkoma_summer《盛夏的幽灵同学》4 页 32 格 59 气泡 **9.04**；oneshot_sky《放学后缝补天空》14 页 64 格 70 气泡 **9.09**；serial_phone《给明天的我》14 页 65 格 69 气泡 **9.03**；oneshot_hell《地狱面试，现在开始》10 页 46 格 47 气泡 **9.01**。每作 REVIEW.md 含 7 维评分、硬伤 0、已知小瑕疵、返工清单、资产清单。
- **候选与返工**：每格 ≥2 候选对比淘汰（Hero 3 候选），picks.jsonl 记录理由；废弃候选在 panels/_rejected/。典型返工：烘焙空白气球（根因 bubble_composition_hint，加 no_bubble_hint 重生成）；同格重复人物（ys_p03_08 MOSS、sky p09_03/p10_03/p11_01/p12_01 改 prompt 重生成、serial p11_01 重生成、p12_03 改单人重生成、hell p09_03 改单人重生成）；p05_02 MOSS 去远处双身；p04_04 MOSS 白浴巾蝴蝶结；全作气泡逐页用 grid_panels+bubble_geom 定位并缩字号重排（ja/zh 双版复核）。
- **终版资产**：全部面板 HD 2×（207 张，RealESRGAN_x4plus_anime_6B）；assemble_all 自动用 panels_hd 重拼日/中 84 页成页；四作封面各 2 候选对比后叠字（均选 c1）；书籍页（扉页/版权页/后记）；PDF 日/中各一版（封面→扉页→正文→版权页→后记）；contact_sheets 日/中连页图逐页复核；pipeline.qa 四作 0 errors / 0 warnings；audit_panels --no-text 207 张 0 小图/0 模糊/0 近重复。
- **已知小瑕疵**：sky p11_04 叠像风格化、p14_04 金鱼云自由；serial 霓虹招牌抽象块状字符、p13 晨景偏黄昏、p11_04 未画光粒消散、p14_03 屏幕内文字由 digital 气泡代替；hell 贝露瞳色在 p02_04/p04_03/p09_04 特写漂移为绿（MOSS 改色会改肤色，保留原版）；yonkoma 少量背景装饰纹理。
- **事故与经验**：name.json 并发写覆盖两次（改串行 patch）；MOSS 去空白气球/改瞳色不可靠；pick.py 索引依赖全量排序，重生成前移走旧候选；RealESRGAN 保存 optimize=True 慢，改 compress_level=1 提速；upscale_batch 最初不识别四格 strips 导致 yonkoma skipped，已修复并补跑。
- **归档与提交**：旧三作 git checkout 恢复 v9.3 原貌后移入 works/_baseline_v93/；skill 升级 v10 并同步到 C:\\Users\\chr\\.agents\\skills\\manga-forge\\SKILL.md；HD 面板/大图按 large-art 策略不入库；本地 git 提交，不推送远端。
