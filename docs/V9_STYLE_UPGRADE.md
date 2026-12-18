# V9 画风升级记录（去 AI 感 + 去吉卜力化 → 现代 Pixiv/Civitai 高热度动画漫画风）

> 触发：用户 2026-12-17 18:10 左右反馈「画风太过 AI」→ 当日 18:15 左右补充「不要过度偏向吉卜力风格，去 pixiv/civitai 借鉴高热度漫画，排出 Top20 做参数与提示词借鉴」。
> 截止目标：2026-12-17 22:00。v7 旧画风完整版不包含在本仓库当前发布内容中。

## 1. 调研与 Top 20

完整榜单、数据来源与借鉴项见 `docs/STYLE_TOP20_BENCHMARK.md`：

- Pixiv 榜单向（2026-12-17 抓取）：日/周/月漫画榜 + 热门标签（《バ美肉おじいちゃん》《会社と私生活-オンとオフ-》《空気が「読める」…》《じいさんばあさん若返る》《魔術学院の担任》《童顔な上司は好きですか？》《人外に「好き」を伝え続けてみた》《ギャル「オタク君一緒に帰ろう♪」》《葬送のフリーレン》《薬屋のひとりごと》）。
- Civitai 高下载画风 LoRA（API 实测）：`Anime Lineart / Manga-like` 209,957 dl、`Fine Anime Screencap XL` 65,041、`MeMaXL Flat Anime Style` 64,471、`Flat Color - Style` 60,982、`Thicker Lines Anime Style` 38,435、`BArtstyle Blue Archive (Krea2 V2 0.8)` 33,700、`Flat Colour Anime` 26,737、`LineAniRedmond` 26,246、`Manga style (Naoki Urasawa)` 7,574（Krea2 10 步/CFG1/LoRA1.3）、`Anime Artstyle Krea 2 Turbo (V4NSOUL)` 1,118（触发词置末尾）。对照：`Ghibli style` 仅 11,624 dl / 690 赞。

## 2. 实际改动

| 项 | v8（Master 手绘，实际偏吉卜力） | v9.3（最终采用） |
|---|---|---|
| oneshot 风格句 | Master Mangaka / cream paper / 1990s children's charm / loose painted backgrounds | `2025 modern TV anime key visual, top Pixiv shounen manga`：粗黑墨线 + 尖锋收笔、平涂赛璐璐、硬边两段阴影、宝石亮色（cobalt blue/coral pink/lemon yellow/mint green）、锐利杏仁眼 + 长睫毛 + 闪亮虹膜、角形下颌、利落高光发束、干净亮色平涂背景 |
| serial 风格句 | Master Mangaka ink + paper grain | `modern seinen suspense anime key visual, top Pixiv dark manga`：锐角黑墨线、纯黑阴影、平涂硬边、靛蓝/石板蓝夜色 + 钠橙/绯红点缀、精细动画眼、干净透视背景、网点/电影感 |
| 人物外貌 | 圆润、rosy round cheeks、big warm eyes | 现代动画比例：sleek bob/pointed tips、sharp almond anime eyes、sparkling highlights、slim、spiky side tufts；保留发夹/丝带/眼镜/服装等识别标志 |
| 场景 | cozy / warm cream walls / warm lamp light / rich painted background | bright modern dining room / 平涂色块 / 干净墨线透视；`style_override` 中 `rich painted background` 清除 |
| 提示词长度与模板 | 300–400 词/格，CPU 文本编码成为瓶颈 | 风格 52–59 词、角色 20–31 词、地点 18–25 词；`detail_boost=false`；Mood/角色一致性/气泡负空间/去文字模板精简，单格 ~180–260 词 |
| 文本编码器 | `CLIPLoader device=cpu`（Qwen3VL-4B 单核 30–50s/张） | `pipeline/comfy.py: krea_t2i_batch` 改为 `device=default`（6GB 显存动态换入换出，GPU 编码），冷启 2 图 50s，稳态与显存受宿主内存压力影响约 20–35s/张；提示词不变，画质一致 |
| Panel LoRA | 无 | 代码支持 `panel_lora/strength/trigger`；**实测 V4NSOUL 0.65 会触发 dynamic-VRAM 每图重挂载（51–64s/张）且 oneshot 仍偏圆脸，故全量关闭**；封面 V4NSOUL 0.6 试片仍偏柔并出现伪汉字招牌，v9b 起 `cover_lora=false` |
| 负向词 | 含 Ghibli 负向（CFG 1.0 实际不生效） | 正向提示词不再出现 Ghibli/watercolor/storybook 等词，全部改为正向现代动画描述 |

## 3. 生成与质量记录

- **r23**：v9.3 纯提示词 + CPU CLIP，完成 oneshot P1–P6（P1 535s 含旧队列等待；P2 266s，P3 276s，P4 290s，P5 350s，P6 415s 含编码变慢前段），逐页 2 候选对比选优，P1–P6 共 29 格全部 2 选 1。
- **r27**：GPU CLIP + 释放宿主内存后，完成 oneshot P7–P12；批次耗时 238s/10 图（23.8s/图）、273s（27.3s/图）、286s（28.6s/图）、294s（29.4s/图）、230s/6 图；P7–P12 共 29 格全部 2 选 1。
- **onshot p04_05 返工**：初版 4 人（多出坐着的女性）；加 overrides「EXACTLY THREE people…one empty chair for Souta」后 r28 c1 得到 3 人 + 空椅（c0 仍 4 人，淘汰），已采用 c1。
- **oneshot 气泡修正**：p02_01 旁白框从 Naho 脸部移到小屋屋顶上方 `[0.26, 0.13]`；其余气泡检查无压脸（p01_03/p01_04 气泡仅在头发边缘）。
- **r28 serial**：serial 14 页用 v9.3 + GPU CLIP 全量 2 候选重生成；逐页审图 2 选 1，P1–P7 完成（P8 批次遇宿主内存抖动仅完成 4/10，且旧候选混杂）。
- **r29 serial P8–P14**：重启 ComfyUI（可用内存恢复）后整段 `--force` 重跑 P8–P14（P8 478s 含冷启，P9 157s，P10 171s，P11 189s，P12 303s，P13 234s，P14 189s；除 P8 外 15.7–30.3s/图），逐页 2 选 1 完成；全作 69/69 终选落盘。
- 说明：r28 期间用户注销重登，导致 ComfyUI 被系统中止一次，重启后从 serial P1 重新生成（未损失已选 oneshot 结果）。之后不再关闭用户的 Edge/ChatGPT 等应用。
- 已知小瑕疵（不阻断，计入 REVIEW 扣分项）：少数道具文字（p05_01 摊位木牌、p05_03 账本手写、serial p05_05/p06_01 笔记本、p06_03? 等）为生成式伪文字纹理，非对话气泡；p04_05 桌面碗数略多于 3。

## 4. 22:00 截止收尾状态（2026-12-17 22:5x 记录）

**已完成**
- 调研与文档：Top 20（`docs/STYLE_TOP20_BENCHMARK.md`）、v9/v9.3 改动（本文件）。
- 代码：`pipeline/generate.py` panel LoRA 支持（字段置空即关闭）与模板精简；`pipeline/comfy.py` `krea_t2i_batch` CLIP `device=default`；新增 `tools/assemble_all.py`。
- 配置：两作 `work.json` v9.3 纯提示词 + `detail_boost=false`；`cast.json`/`name.json` 现代动画外貌/场景/气泡修正；`p04_05` 三人+空椅 overrides；`p02_01` 旁白框上移；`art_manifest.json` 记录更新。
- 面板：oneshot 58/58（r23 P1–P6、r27/r25 P7–P12、r28 p04_05 返工 c1）、serial 69/69（r28 P1–P7、r29 P8–P14），全部每格 2 候选对比后 `tools/pick.py` 落盘（候选 116+138 张）；`pipeline.qa` 两作 0 errors / 0 warnings。
- 评审：两作 `REVIEW.md` 阶段性评分 8.33 / 8.37（基于终选格、候选对比与写植配置；待最终成页 QA 复核）。
- 旧 v7 完整成页/HD 不包含在本仓库当前发布内容中。

**未完成（22:00 截止时）**
- 封面：r30 用旧 V4NSOUL-LoRA 封面提示词生成，oneshot 仅得 2 张试片（21:43，偏柔、木牌出现伪汉字），未采用；serial 试片批次被中止。随后 v9b 把封面改为无 LoRA 的现代动画提示词（`cover_lora=false`），r31 启动后因宿主重启（约 22:49）取消，未产出候选；无 `cover_ja`/`cover_zh`（旧试片自动拷贝 `cover_raw.png` 已清理；旧试片本体保留在 ignored 的 `covers/candidates/` 供对照）。
- HD 2×：`panels_hd/` 两作均为空（旧 v7 HD 已删除）；Real-ESRGAN 批量放大未执行。
- 最终成页：两作日/中 26 页均未按 v9.3+HD 重拼。仅 oneshot 日文 `pages/p01..p05.png` 为 v9.3 非 HD 预览（19:06–19:08）；其余页与全部中文页仍为 v7 旧页。
- QA contact sheets（v9 成页）与 PDF 未生成（`out/` 为空）。
- 22:49 宿主重启后 ComfyUI 未再启动（8001 down），GPU 空闲；未再操作或关闭用户的 Edge/ChatGPT 等应用。

**恢复后命令（先启动 ComfyUI，等 `/system_stats` 返回 200；不要关闭用户应用）**
```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
# 1) 无 LoRA 封面（v9b），每作 2 候选；审图后选优并叠字
& $py -X utf8 -m pipeline.generate --work works\oneshot_lost --stage covers --candidates 2 --force
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage covers --candidates 2 --force
& $py -X utf8 tools\pick_cover.py --work oneshot_lost --candidate <0|1>
& $py -X utf8 tools\make_covers.py --work works\oneshot_lost
& $py -X utf8 tools\pick_cover.py --work serial_tuesday --candidate <0|1>
& $py -X utf8 tools\make_covers.py --work works\serial_tuesday
# 2) 全部终选格 Real-ESRGAN 2× HD
& $py -X utf8 tools\upscale_batch.py --works oneshot_lost,serial_tuesday --force
# 3) 两作日/中成页（assembly 会优先用 panels_hd）
& $py -X utf8 tools\assemble_all.py --works oneshot_lost,serial_tuesday --edition both --workers 4
# 4) QA contact sheets、PDF，按最终成页复核 REVIEW.md
& $py -X utf8 tools\contact_sheets.py --work oneshot_lost --pages
& $py -X utf8 tools\build_pdf.py --work works\oneshot_lost
# serial_tuesday 同理
```
