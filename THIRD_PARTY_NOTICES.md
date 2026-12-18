# Third-party notices

## Code

The pipeline code in this repository is original work released under the GNU Affero General Public License v3.0 (AGPL-3.0).

## Fonts (SIL Open Font License 1.1)

The `fonts/` directory contains unmodified fonts downloaded for manga lettering:

| File | Font | Source | License |
|---|---|---|---|
| ZenAntique-Regular.ttf | Zen Antique | Google Fonts (ofl/zenantique) | OFL-1.1 |
| ZenMaruGothic-Bold.ttf | Zen Maru Gothic | Google Fonts (ofl/zenmarugothic) | OFL-1.1 |
| YujiSyuku-Regular.ttf | Yuji Syuku | Google Fonts (ofl/yujisyuku) | OFL-1.1 |
| MochiyPopOne-Regular.ttf | Mochiy Pop One | Google Fonts (ofl/mochiypopone) | OFL-1.1 |
| LXGWWenKai-Regular.ttf | LXGW WenKai | github.com/lxgw/LxgwWenKai | OFL-1.1 |
| MaShanZheng-Regular.ttf | Ma Shan Zheng | Google Fonts (ofl/mashanzheng) | OFL-1.1 |
| ZCOOLKuaiLe-Regular.ttf | ZCOOL KuaiLe | Google Fonts (ofl/zcoolkuaile) | OFL-1.1 |
| NotoSerifJP-VF.ttf | Noto Serif JP | Google Fonts (ofl/notoserifjp) | OFL-1.1 |
| NotoSerifSC-VF.ttf | Noto Serif SC | Google Fonts (ofl/notoserifsc) | OFL-1.1 |
| KaiseiDecol-Bold.ttf | Kaisei Decol | Google Fonts (ofl/kaiseidecol) | OFL-1.1 |

## Models and LoRAs (not redistributed)

Generated images were produced locally with:

- Krea 2 Turbo int8 (`krea2_turbo_int8_convrot.safetensors`) and Qwen3-VL 4B text encoder, Qwen-Image VAE (Comfy-Org / Krea 2; see model licenses).
- `krea2_style_reference.safetensors` (ostris krea2_turbo_style_reference; see model card).
- `krea2_anime_v4nsoul.safetensors` (Civitai 2759847; see model card) — optional for color covers.
- Optional MOSS-Image SFT int8 + edit LoRA (Comfy-Org/MOSS-Image, Apache-2.0; edit LoRA by community, see model card).

No model weights or LoRA files are included in this repository.

## Reference manga pages (internal research only, NOT included)

For layout and pacing research only, official free preview pages of classic manga
(Doraemon, Detective Conan, Gintama, Osomatsu-san, a 4-koma sample) and a locally
provided 13 Sentinels official anthology EPUB were analyzed. They are kept outside
this repository under the local temp workspace and are not redistributed.
No characters, stories, dialogue, or artwork from these references are reproduced
in the original works of this project.
