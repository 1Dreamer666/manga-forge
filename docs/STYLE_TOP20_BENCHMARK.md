# 画风标杆 Top 20：Pixiv 热门漫画 × Civitai 高热度画风 LoRA（2026-12-17 调研）

> 目的：纠正 v8「Master 手绘」提示词实际产出的 **吉卜力化** 倾向（圆脸幼态、水粉/水彩感背景、奶油纸色、怀旧儿童绘本味）。
> 调研时点：2026-12-17 18:10–18:20（CST）。Civitai 数据取自官方公开 API `sort=Most Downloaded`；Pixiv 取自公开排行榜页面（Weekly 12/10–12/16/2026、Monthly 11/17–12/16/2026、Daily 12/16/2026）与热门标签页。
> 说明：Civitai 是模型/LoRA 站，其「高热度漫画风格」= 高下载画风 LoRA；Pixiv 是作品站，其「高热度漫画」= 排行榜连载与热门标签。两边各取 10 项组成 Top 20。

## 关键发现（先看结论）

1. **吉卜力并非当下高热度方向**：Civitai `Ghibli style (Kiki's Delivery Service)` LoRA 仅 11,624 下载 / 690 赞；而头部漫画/动画画风 LoRA 是 `Anime Lineart / Manga-like` **209,957 dl / 21,468 赞**、`Fine Anime Screencap XL` 65,041 dl、`MeMaXL Flat Anime Style` 64,471 dl、`Flat Color - Style` 60,982 dl——相差 5–18 倍。
2. **高热度风格的共同点**：① 清晰、粗细有别的黑墨线稿；② 平涂赛璐璐 + 硬边两段阴影；③ 明亮干净、饱和度明确的配色；④ 现代动画比例的脸（大而有神的眼睛、清晰高光、发丝利落）；⑤ 背景是干净的透视块面/ anime screencap 式美术，而不是水彩/水粉晕染。
3. **v8 产出的吉卜力味来源**（已定位）：`style_prompt` 里的 `warm cream paper`、`children's manga charm`、`loose graphic painted backgrounds`；`style_override` 里的 `rich painted background`、`warm golden storage aisle bokeh`；`cast.json` 里 Souta 的 `rosy round cheeks`、`cheeks`/圆眼；以及色彩词偏橄榄绿/奶油黄/砖红。v9 全部替换。
4. **可直接借的参数**：Krea 2 Turbo 生态的 Carefull Style / Naoki Urasawa / 官方 LoRA 均推荐 `CFG 1.0`、`euler + beta/simple`、8–10 步、LoRA 权重 0.8–1.3；本管线继续用 `6 steps / CFG 1.0 / euler-beta`（6 步为省时，CFG 1.0 与各家一致）。V4NSOUL 0.65 仅试片启用，因动态显存下每图重挂载（51–64s/张）且 oneshot 仍偏圆脸，**全量关闭**（见 C 节）。
5. **注意适用范围**：v9 只重写 **color/manga 动漫风格**；不采用 Civitai 上偏成人/写真/3D 的 LoRA，不引入任何受版权保护的角色 LoRA；只借「画风语言 + 参数」。

---

## A. Pixiv 高热度漫画 Top 10（榜单优先，2026-12 采样）

| # | 作品 / 作者 | 热度依据（2026-12-17 抓取） | 可借鉴的演出/画风要点 | 转写进提示词的要点 |
|---|---|---|---|---|
| 1 | **バ美肉おじいちゃん**（魔木） | Pixiv Manga 月榜 #1（11/17–12/16）、周榜 #2 | 现代 Web 漫画的干净数码线稿 + 平涂；表情夸张直接，吐槽节拍快，角色识别度高 | `expressive modern anime faces`、`bold black ink lineart`、`flat cel shading` |
| 2 | **会社と私生活-オンとオフ-**（金沢真之介） | Pixiv Manga 周榜 #1（12/10–12/16） | 轻喜剧日常比例克制、白底留白干净、对白气泡与表情距离近，画面不堆背景 | 干净背景/负空间、无多余道具堆砌；保留 `bubble_safe` 负空间提示 |
| 3 | **空気が「読める」新入社員と不運な先輩の話**（鳥原習） | Pixiv Manga 月榜 #2 | 上班族日常，扁平色块 + 干净棚拍感背景，眼睛高光清楚、脸色红晕只用一档 | `flat color blocks`、`crisp highlights`、克制的腮红（不要水彩晕染） |
| 4 | **じいさんばあさん若返る**（新挑限） | Pixiv Manga 周榜 #3 | 喜剧变脸夸张、粗轮廓线、情绪符号（汗/怒筋）直接，色彩新鲜 | `bold outline`、`exaggerated comedic expressions`、`anger vein / sweat drops`（沿用现有 override） |
| 5 | **魔術学院の担任**（魔木） | Pixiv Manga 日榜 #1（12/16） | 校园奇幻，明快配色、角色发型轮廓干净、背景简化不抢主体 | 明亮多色但每页主色清晰；`clean ink-perspective backgrounds` |
| 6 | **童顔な上司は好きですか？**（Perico） | Pixiv Manga 日榜 #2（12/16） | 轻恋爱喜剧，细线 + 平涂，脸部特写多，眼神/脸红层级分明 | 特写表情靠眼睛高光与眉毛形状，而不是靠背景烘托 |
| 7 | **人外に「好き」を伝え続けてみた**（ほしもり） | Pixiv Manga 月榜 #3 | 人外角色拟人化，非人角色（鸟/兽头）表情靠姿态与眼形，色块简洁 | 对 Tobi/Kotatsu 等非人角色：保持轮廓清楚、不用写实羽毛/毛发渐变 |
| 8 | **ギャル「オタク君一緒に帰ろう♪」**（御家かえる） | Pixiv Manga 月榜 #4 | 高饱和校园喜剧，发色/服装对比强，人物外轮廓粗、背景留白多 | `bright clear colors`、`bold outer contours`、白底/浅色块背景 |
| 9 | **葬送のフリーレン**（山田鐘人 / アベツカサ） | Pixiv 热门标签 73,528 作品（排行页热门标签模块） | 安静克制的留白与视线引导，细线+柔和赛璐璐；适合情感/回忆页（本作 P6/P8） | 情感页：干净柔和的赛璐璐色块 + 留白，不画厚涂背景；仅作节奏参考 |
| 10 | **薬屋のひとりごと**（日向夏 / ねこクラゲ） | CBR「Japan Top Manga 2026」票选 #1（1,200 票） | 宝石色系、清晰动画线、发饰/服装细节丰富、眼睛表现力强 | `bright clear colors`、清晰发丝与配饰；女主 Naho / Hina 的眼睛高光与发丝描写 |

> 补充：Pixiv 热门标签里 `4コマ漫画` 123,597 作品，说明本作 4 格短篇《床底下的面试》所在品类在日本依然是大盘；但本次风格调整针对两部全彩单行本短篇/连载。

## B. Civitai 高下载漫画/动画画风 LoRA Top 10（API 实测，2026-12-17）

| # | 模型 / 作者 | 热度（dl / 赞） | 训练/触发与推荐参数 | 借鉴到 v9 的提示词/参数 |
|---|---|---|---|---|
| 1 | **Anime Lineart / Manga-like Style**（CyberAIchemist） | 209,957 / 21,468 | 触发 `lineart, monochrome`；作者注：整体更偏「漫画风」而非纯线稿，**较低 CFG 线条更细** | 首位写 `crisp bold black ink lineart, varied line weight`；以「漫画」而非纯线稿为目标；不采用其黑白触发词（本项目全彩） |
| 2 | **Fine Anime Screencap XL**（WhiteZ） | 65,041 / 5,333 | 触发 `anime screencap, anime coloring`；权重 0.7–1.2 | 借用「TV 动画赛璐璐上色」的干净感：`clean flat cel shading, hard-edged two-tone shadows, crisp highlights` |
| 3 | **MeMaXL Flat Anime Style**（Fish788） | 64,471 / 4,414 | 触发 `memaxl6_a/b/c`；训练集为 2018–2024《Megami》杂志插画 | 现代动画插画比例与平涂：`modern anime faces, big lively eyes, dynamic hair` |
| 4 | **Flat Color - Style**（motimalu） | 60,982 / 6,258 | 触发 `flat color`；v-pred 下强调平色块与强黑位 | 禁用厚涂渐变的依据：`flat cel colors, hard-edged shadows`；负向加入 `glossy digital painting, airbrushed gradients` |
| 5 | **Thicker Lines Anime Style LoRA Mix**（CyberAIchemist） | 38,435 / 3,938 | 针对多数二次元底模「粉彩感、线条偏细」的补齐；强度 1.0 | `bold outer contours, varied line weight`；负向删去粉彩/水彩感（`soft pastel painterly`） |
| 6 | **BArtstyle | Blue Archive Art Style (Anime Flat Color)**（4BEraser） | 33,700 / 2,881 | 有 Krea 2 V2 版本；触发 `azure youth anime art style`；作者实测 Krea2 最佳权重 **0.8**；定位为 high-contrast / flat color 模块 | 验证 Krea2 上平涂画风 LoRA 权重带 0.6–0.8；本管线取 0.65 |
| 7 | **Flat Colour Anime**（CrasH） | 26,737 / 2,011 | 平涂动画色块 | 配色词改为明亮清透的 `sky blue, coral red, sunny yellow, fresh green`，去掉橄榄绿/奶油纸底色 |
| 8 | **LineAniRedmond - Linear Manga Style**（artificialguybr） | 26,246 / 2,341 | 触发 `Lineart / LineAniAF`；线性漫画线稿 | 背景也用清晰墨线透视（`clean ink-perspective backgrounds`），不再用 loose painted 背景 |
| 9 | **Manga style (Naoki Urasawa)**（Yofaraway） | 7,574 / 547 | Krea 2 Turbo 实测：`10 steps / CFG 1 / Euler / simple`，LoRA 1.3；另有 MOSS/Klein/ZIT 参数 | 悬疑作《被擦掉的星期二》借其成熟写实系紧张感：`sharp angular ink linework, solid black shadows, high-tension cinematic staging`；参数保持 Krea2 的 CFG 1.0 |
| 10 | **Anime Artstyle Krea 2 Turbo（V4NSOUL）**（DervlexArt） | 1,118 / 23（Krea2 垂直品类） | 触发词**必须追加在提示词末尾**：`in the style of V4NSOUL, 2d, drawing, anime`；本地已有 `krea2_anime_v4nsoul.safetensors` | **试片启用、全量关闭**：v9.1 试片以 `panel_lora = krea2_anime_v4nsoul.safetensors`、`strength = 0.65`、触发词置末尾实测（serial 有改善，但 oneshot 仍偏圆脸，且每图重挂载使单张 51–64s vs 无 LoRA 25–37s）；最终 `panel_lora=""`。封面也曾试 V4NSOUL 0.6，仍偏柔并出现伪汉字招牌，v9b 起 `cover_lora=false` |

**候补/参数旁证**（未进前十但同向）：`Carefull Style [Krea 2]`（11,254 dl；Krea2 Turbo 1280×1856 / euler+bèta / 8 steps / CFG 1，触发 `Anime carefull_time style.`）；`Flat Colour Anime`（26.7k）；`Vixon's Anime/Manga Styles - 90's Anime`（7,649 dl）；`Krea 2 Official Loras`（8 steps / guidance 0.0 / LoRA 1.0）。反面参照：`Ghibli style (Kiki's Delivery Service)` 仅 11,624 dl / 690 赞，热度显著低于上述平涂/线稿/赛璐璐系。

---

## C. 落地到本项目的修改（v9，2026-12-17 18:15 起）

1. **`work.json`（两作）**
   - `style_prompt`：重写为「现代日本全彩漫画 / Pixiv 顶级动画风」；删掉 `warm cream-paper`、`children's manga charm`、`loose painted backgrounds`、`printed paper grain`（仅悬疑保留极轻 grain）；加入 `crisp bold black ink lineart, varied line weight, clean flat cel shading, hard-edged two-tone shadows, bright clear colors...`；末尾明确负向 `not painterly watercolor, not Ghibli storybook, not glossy AI, not 3D`。
   - `negative`：追加 `Studio Ghibli, Ghibli style, watercolor painting, gouache illustration, storybook art, children's picture book, soft pastel painterly, loose wash, muddy muted colors`。
   - LoRA 支持已加入 `panel_lora/panel_lora_strength/panel_lora_trigger`（v9.1 曾启用 V4NSOUL 0.65），但因动态显存下 LoRA 重挂载把单张从 25–37s 拖到 51–64s，全量阶段改回纯提示词（字段置空），保留代码能力；封面先试 V4NSOUL 0.6（试片仍偏柔并出现伪汉字），v9b 起 `cover_lora=false`。
   - `detail_boost_text`：改为现代动画赛璐璐收尾句（sharp clean ink contours / vivid flat cel colors），去掉 brush-pen / paper grain。
   - 旧提示词存档：`style_prompt_prev_v7`、`style_prompt_prev_v8master`。
2. **`name.json`**：清理消费级/吉卜力倾向的 `style_override`（`rich painted background` → `clean graphic background with crisp ink perspective`；P6 情感页去掉 `warm golden storage aisle bokeh, rich painted background`；`nostalgic argument` → `bittersweet emotional argument`）。
3. **`cast.json`**：Souta 去掉 `rosy round cheeks`、眼睛改 `bright expressive anime eyes`；Naho 眼睛改 `large expressive warm brown eyes`（不动发型/发夹/服装标志物）。
4. **`pipeline/generate.py`**：`build_panel_prompt` 末尾可追加 LoRA 触发词；`generate_panels` 的 job 带 `lora` / `lora_strength`，`krea_t2i_batch` 已支持共享 `LoraLoaderModelOnly`；manifest/日志记录 LoRA 与权重（字段置空时行为与原管线一致）。
5. **采样参数（保持不变）**：Krea 2 Turbo int8 `krea2_turbo_int8_convrot.safetensors` + `qwen3vl_4b_fp8_scaled` 文本编码 + `qwen_image_vae`；`6 steps`、`CFG 1.0`、`euler/beta`、`panel_megapixels 0.36`（按格面积自适应 0.40–0.36 MP 上下限），每格 2 候选。与 Carefull/Krea2 官方/Naoki Urasawa 的 Krea2 配置相比只少步数（时间预算），CFG/sampler 家族一致。
6. **验证流程与试片结果（r19/r20/r21）**
   - `r19`（v9 + V4NSOUL LoRA 0.65）：serial 的 `p07_05 / p11_02` 已是锐利现代动画脸 + 平涂赛璐璐 + 干净透视背景；但 `oneshot p01_01` 仍偏圆脸吉卜力，且 dynamic-VRAM 下 LoRA 每个 job 触发 `graph breaks: 4` 与 `256 patches attached` 重挂载，实测 **51–64s/张**（无 LoRA 为 25–37s/张，约慢 2 倍），全量 260 张来不及。
   - `r20`（v9.1 纯提示词，关 LoRA）：serial `p11_02` 依然保持现代动画感（锐利侧脸、平涂、清晰线稿），证明悬疑作不依赖 LoRA；oneshot `p01_01` 仍偏吉卜力 → 确认「小孩 + 家庭 + cozy/暖灯」的语义先验压过了风格词。
   - `r21`（v9.2 纯提示词，强化 oneshot）：把提示词改为 `2025 modern Japanese TV anime key visual, stylish shounen manga illustration`，加入 `sharp almond-shaped anime eyes with long upper lashes, angular anime jawline, sleek hair locks with glossy highlight bands, vivid jewel-bright colors (cobalt blue, coral pink, lemon yellow, mint green)`；Naho/Souta 外貌重写（sleek bob/pointed tips、spiky side tufts、big sparkling eyes）；客厅/仓库地点描述去掉 `cozy/warm cream walls/warm lamp light`，面板字段 `cozy` 清除。试片 `p01_01`：Naho 已转为现代动画锐利脸，Souta 头发变刺猬短发、眼睛高光更锐，背景变为干净平涂色块，水彩/水粉感消失。
   - **v9.3 压缩加速**：首轮全量（r22）实测长提示词（单格 300–400 词）CPU 文本编码耗时高，P1 单页 374s。压缩风格句到 52–59 词、角色外貌到 20–31 词、场景描述到 18–25 词，`detail_boost=false`，并精简通用模板（Mood/角色一致性/气泡负空间/去文字句），单格总词数回到 ~250 词；r23 P1 生成阶段回落到 ~4.7 分钟/页。
   - **文本编码器移到 GPU（r26/r27）**：实测 CPU 上 Qwen3VL-4B 单核编码 250–350 词需 30–50s/张，是真正瓶颈；系统内存被浏览器/网盘占用导致 dynamic-VRAM 权重换页时更会退化到 60–90s/张。清理后台内存占用后，把 `krea_t2i_batch` 的 `CLIPLoader` `device` 从 `cpu` 改为 `default`（`krea2_t2i_batch` 动态显存下文本编码器暂驻 GPU、采样前自动卸载），2 图冷启动测试 50.3s、稳态约 20–33s/张，采样 6 步仍稳定 2s/it。全量剩余页用 r27 继续。
   - **最终配置**：全量 26 页（oneshot 12 + serial 14）使用纯提示词 v9.3、每格 2 候选重生成（oneshot：r23 P1–P6、r25/r27 P7–P12、r28 p04_05 返工；serial：r28 P1–P7、r29 P8–P14），不启用 panel LoRA（V4NSOUL 面板与封面最终均不启用）；负向词因 CFG 1.0 实际不生效，故所有「不要吉卜力」均改写为正向的现代动画描述，正向提示词中不出现 Ghibli/watercolor/storybook 等词。
   - **r23 P1 试片复核**：Naho 变为锐利现代动画脸（长睫毛、杏仁眼、高光虹膜），Souta 刺猬短发 + 光泽大眼，背景为干净平涂色卡与清晰透视，完全脱离「圆脸+水粉+奶油纸」的吉卜力观感；P1 五格 2 选 1 已完成。
   - **截止状态（2026-12-17 22:00）**：127 格终选全部完成（oneshot 58/58、serial 69/69，每格 2 候选均落盘），`pipeline.qa` 两作 0 errors / 0 warnings；`REVIEW.md` 为阶段性评分（8.33 / 8.37）。无 LoRA 封面重生成、HD 2×、最终成页、QA contact sheets 与 PDF 均未在截止前完成，详见 `V9_STYLE_UPGRADE.md` 第 4 节。

## D. 数据来源

- Civitai API（2026-12-17）：`https://civitai.com/api/v1/models?sort=Most%20Downloaded&types=LORA&query=...`，以及 `/models/{id}` 详情（下载量、触发词、推荐权重与 Krea2 参数）。
- Pixiv 公开页（2026-12-17）：`ranking.php?mode=weekly&content=manga`、`mode=monthly&content=manga`、`mode=daily&content=manga`、`ranking.php` 热门标签模块。
- CBR：Japan Top Manga Series 2026 票选（《薬屋のひとりごと》1,200 票居首；《葬送のフリーレン》1,118 票）。
