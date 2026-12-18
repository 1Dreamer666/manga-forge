# 操作手册（WORKFLOW）

## 环境

```powershell
$py = "D:\Program_files\anaconda\envs\MangaNinjia\python.exe"
$comfyPy = "C:\NEED_FOR_SYSTEM_CHR\.venv\Scripts\python.exe"
cd F:\TEMP\anime\manga-forge
```

- 6 GB RTX 3060 Laptop；ComfyUI-MOSS 在 `F:\TEMP\anime\ComfyUI-MOSS`（端口 8001）。
- 启动：
  ```powershell
  & $comfyPy F:\TEMP\anime\ComfyUI-MOSS\main.py --listen 127.0.0.1 --port 8001 --lowvram --fp16-vae
  ```
  等待 `http://127.0.0.1:8001/system_stats` 返回 200（约 20–40 秒）。
- 结束：`Get-NetTCPConnection -LocalPort 8001 -State Listen` 找 PID 后 `Stop-Process -Id <pid> -Force`，确认 `nvidia-smi` 0 MiB。
- 模型：`krea2_turbo_int8_convrot.safetensors`、`qwen3vl_4b_fp8_scaled.safetensors`、`qwen_image_vae.safetensors`、`krea2_style_reference.safetensors`；备选 MOSS：`moss_image_sft_int8_convrot.safetensors` + `moss_image_edit_lora_rank_64_bf16.safetensors` + `qwen3.5_9b_w4a8_gptq.safetensors` + `flux2-vae_small.safetensors`。

## 0. 文字阶段（零 GPU）

```powershell
& $py -X utf8 -m pipeline.qa --work works\yonkoma_bed
& $py -X utf8 -m pipeline.qa --work works\oneshot_lost
& $py -X utf8 -m pipeline.qa --work works\serial_tuesday

# 占位拼页（检查版式/气泡/写植；不调用 GPU）
& $py -X utf8 -m pipeline.assemble --work works\serial_tuesday --edition both --placeholder --out "$env:TEMP\mf_placeholder\serial"
```

看 `qa` 输出：`errors` 必须 0；`warnings` 逐条处理。当前三部作品均 0 errors / 0 warnings。

修改 `name.json` 时的要点：
- 每页 `panels` 顺序 = 阅读顺序（RTL：层内右→左，层间上→下）。模板的列宽写“左→右”，程序自动反转。
- 4 格用 `t4_1_2_1` 等；5 格常用 `t5_classic`（2-2-1）、`t5_1_2_2`、`t5_2_1_2`、`t5_2_2_1`、`t5_1_3_1`；6 格 `t6_*`；特殊斜切 `t4_slant`、`t3_slant_big`、`t5_slant_mid`。
- 场景首格必须 `shot: wide`（或加 `establishing: true`）；同一页 `scene` 相同则不会重复检查。
- 气泡 `pos` 与 `tail` 均为相对所属面板的 0–1 坐标；`tail` 指向说话人。
- 页面级气泡（跨格）写在 page 的 `bubbles`/`sfx`，坐标为整页 0–1（`draw_bubble` 会用整页矩形，自动 clamp 到页面内）。

## 1. 角色/场景参考图

```powershell
& $py -X utf8 -m pipeline.generate --work works\yonkoma_bed --stage refs --dry-run
& $py -X utf8 -m pipeline.generate --work works\yonkoma_bed --stage refs
```

- 输出 `refs/<cid>_sheet.png`、`refs/<cid>_a1.png`、`refs/loc_<id>.png`。
- 生成后**逐张打开检查**：单人? 白底? 无文字? **全彩**干净动画线稿+柔和上色? 配色与标志物（眼镜/帽子/领带/发卡）是否正确? 不满足就 `--only <name> --force` 重抽（`--only Yui` 会重做该角色所有参考）。
- 参考图尺寸：角色 1024×1536；场景 `loc_ref_size` 默认 1216×832（work.json 可改）。
- 参考图本身也是“作品资产”，记入 `generation_log.jsonl`（stage=ref）。

## 2. 分镜生成

先 dry-run 看尺寸与参考数量（不会上传/生成）：

```powershell
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage panels --dry-run
```

按页/格生成：

```powershell
# 先试 1 页、2 候选，人工看风格与角色一致性
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage panels --pages 1 --candidates 2
# 单格重抽（会覆盖 panels/<id>.png）
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage panels --only p01_03 --force --candidates 2
# 批量（已存在的 final 自动跳过）
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage panels --pages 2,3,4
```

- 候选保存于 `panels/candidates/<id>_c{i}_s{seed}.png`；`c{i}` 中 i=0 的候选会自动复制到 `panels/<id>.png`（若 final 不存在或 `--force`）。 **按用户 2026-12-15 决定：每格至少生成 2 张候选对比淘汰**（--candidates 2）；若已存在黑白图，改全彩 prompt 重生成并至少比较 2 张，彩色得分须 > 黑白基线 ×0.9 才替换。
- 选优：`python tools\pick.py --work works\serial_tuesday --id p01_03 --candidate 1`。
- 每次生成写 `generation_log.jsonl`，成功后更新 `art_manifest.json`。
- 参考预算：`max_refs` 默认 3。无角色且无场景参考的纯背景格走纯文生图（`krea_t2i`）。
- 失败/崩坏：优先改 `name.json` 的 `action`（写清左右/朝向/构图/景别），或调 `crop` 焦点；必要时换 seed 重抽。
- 6 GB 显存提示：不要并发；每 20–30 张建议重启一次 ComfyUI；若 OOM，减少 steps 或把 `panel_megapixels` 降到 0.85。
- **分辨率陷阱**：本机 `EmptyFlux2LatentImage` 只输出请求的 1/2（请求 1024×1536 → 512×768）。生成后必须用 PIL 核对尺寸；本项目已改用 `EmptyLatentImage`。

## 3. QA 图与选优

```powershell
& $py -X utf8 -m pipeline.qa --work works\serial_tuesday --panels
& $py -X utf8 -m tools.contact_sheets --work works\serial_tuesday --candidates --pages
```

- `qa/panels_pXX.jpg`：每页所有已生成分镜的大图总览（含 id / shot / angle）。
- `qa/candidates/<id>.jpg`：同一格多候选对比（仅 `--candidates` 且候选数 >1）。
- `qa/pages_ja.jpg` / `qa/pages_zh.jpg`：成品页缩略图（需先拼页）。
- 逐页视觉检查并按 `docs/RUBRIC.md` 评分；把问题格 id 与修正动作记进 `ITERATION.md`。

## 4. 拼页与写植

```powershell
# 占位（无 panel 图时也可看版式/气泡）
& $py -X utf8 -m pipeline.assemble --work works\serial_tuesday --edition both --placeholder --pages 1
# 真实页面（缺图会报错；若仍有缺图可暂时加 --placeholder 定位）
& $py -X utf8 -m pipeline.assemble --work works\serial_tuesday --edition both
```

- 输出 `pages/pXX.png`（日文）与 `pages/pXX_zh.png`（中文）。
- 页面尺寸 1400×2000；边框 5 px；默认 `monochrome: false` 保留全彩（全彩是默认路线；黑白作品按评分规则总分 ×0.9，仅作对照实验）。
- 气泡自动大小；如果气泡压到脸/关键道具，调整 `name.json` 的 `pos`（中心）与 `tail`（指向说话人），或 `size`（0.8–1.1）。
- 日文竖排字体：故事 `ZenAntique`，四格 `ZenMaruGothic-Bold`；中文 `LXGWWenKai`；SFX 见 work.json / `lettering.py` 默认。
- 写植外观检查：打开 `pages/pXX.png` 与 `pXX_zh.png` 对照，重点看长台词是否自动缩字号、旁白黑框竖排方向、SFX 是否压住人脸。

## 5. 封面与 PDF

```powershell
& $py -X utf8 -m pipeline.generate --work works\serial_tuesday --stage covers
& $py -X utf8 -m tools.make_covers --work works\serial_tuesday
& $py -X utf8 -m tools.build_pdf --work works\serial_tuesday
```

- 封面图走 Krea2 文生图（彩色），默认带 V4NSOUL LoRA 0.6（可用 work.json `cover_lora: false` 关闭）。
- `make_covers.py` 用程序叠标题（JP 竖排/横排标题框 + ZH 标题），不依赖模型写字。
- `build_pdf.py` 按 `p01..pNN` 顺序合并，若存在 `covers/cover_<ed>.png` 则作为第一页。

## 6. 质量门槛（Definition of Done）

1. `pipeline.qa`：errors 0，warnings 0（或已记录豁免理由）。
2. `pipeline.qa --panels`：missing 0，small 0，near_duplicates 0。
3. 每页都有终选分镜图；无占位图。
4. 逐页视觉审查通过：角色一致、无乱码/多余文字、气泡不挡脸、翻页钩子成立、镜头有变化、> 8.5 分（见 RUBRIC）。
5. 封面 + 两版 PDF + `art_manifest.json` + `generation_log.jsonl` 齐全。
6. 参考漫画原页、模型权重、临时测试图没有进入仓库。

## 7. 目录与文件约定

- 分镜 id：`p<页>_<序号>`，如 `p03_07`；四格同样 8 格顺序编号（右条 1–4，左条 5–8）。
- `art_manifest.json`：只记最终分镜（选中的候选）；`generation_log.jsonl`：所有生成（含候选、失败不计）。
- `panels/prompts/<id>.txt`：最终提示词 + 负向 + 参考列表，复现用。
- 场景 id 与 `cast.json.locations` 对应；`refs/loc_<scene>.png` 存在时自动作为参考/场景描述。
- 角色 id 与 `cast.json.characters` 对应；参考文件按 `refs/<cid>_sheet.png`、`_a1.png`、`_a2.png` 命名。

## 8. 故障排查

| 现象 | 处理 |
|---|---|
| `ConnectionRefusedError` 8001 | ComfyUI 未启动或已停；先启动并等 system_stats 200 |
| prompt rejected `value_not_in_list` | 模型/LoRA 名不在列表；检查 `models/` 与 work.json |
| 生成 OOM / 很慢 | 关闭其他占用显存的进程；单张执行；重启 ComfyUI；降 steps/megapixels |
| 角色不像/换装 | 重做更干净设定图；每格 prompt 重复 appearance；必要时把锚点加到参考预算 |
| 画面出现文字/气泡/画框 | 提示词后缀必须保留 `no text, no letters, no speech bubbles`；构图仍错则重抽 |
| 拼页气泡溢出/压脸 | 调 `pos`/`tail`/`size`；长台词拆成两个气泡或改短 |
| 中文出现缺字/方块 | 换 `fonts/LXGWWenKai-Regular.ttf`（已覆盖简体常用字）；避免生僻字 |
