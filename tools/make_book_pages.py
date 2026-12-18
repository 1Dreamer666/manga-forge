# -*- coding: utf-8 -*-
"""Generate book furniture pages (title page, credits, afterword) for both editions.

Usage: python tools/make_book_pages.py --work works/<work>
Outputs: works/<work>/book/book_{title,credits,afterword}_{ja,zh}.png (1400x2000, same as pages)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.layout import PAGE_H, PAGE_W  # noqa: E402
from pipeline.lettering import FontBook, render_horizontal, render_vertical  # noqa: E402

FONT_DIR = ROOT / "fonts"


def _font(name: str, size: int):
    return ImageFont.truetype(str(FONT_DIR / name), size)


def _center_text(d: ImageDraw.ImageDraw, xy, text, font, fill=(20, 20, 20)):
    d.text(xy, text, font=font, fill=fill, anchor="mm")


def make_title(work: dict, edition: str, style: str) -> Image.Image:
    ja = edition == "ja"
    title = work.get("title_jp" if ja else "title_zh", work.get("title_jp", ""))
    img = Image.new("RGB", (PAGE_W, PAGE_H), (252, 251, 247))
    d = ImageDraw.Draw(img)
    # thin double frame
    d.rectangle((70, 70, PAGE_W - 70, PAGE_H - 70), outline=(25, 25, 25), width=4)
    d.rectangle((84, 84, PAGE_W - 84, PAGE_H - 84), outline=(25, 25, 25), width=1)
    accent = work.get("accent_color") or (36, 92, 170)
    d.rectangle((84, 84, PAGE_W - 84, 94), fill=tuple(accent))
    fb = FontBook(style)
    if ja:
        fsize = 150 if len(title) <= 7 else (124 if len(title) <= 10 else 104)
        block = render_vertical(title, fsize, (18, 18, 22, 255), fb, ["jp_dialogue", "jp_dialogue_fallback"], 99,
                                col_pitch=1.22, cell_pitch=1.06)
        img.paste(block.image, ((PAGE_W - block.width) // 2 + 60, 330), block.image)
        sub = "オリジナル漫画"
        f2 = _font("ZenAntique-Regular.ttf", 40)
        d.text((260, 1480), sub, font=f2, fill=(60, 60, 70), anchor="mm")
        d.text((260, 1560), "manga-forge original", font=_font("ZenAntique-Regular.ttf", 28), fill=(120, 120, 130), anchor="mm")
    else:
        fsize = 140 if len(title) <= 7 else (116 if len(title) <= 10 else 96)
        fname = "LXGWWenKai-Regular.ttf"
        f1 = _font(fname, fsize)
        while d.textlength(title, font=f1) > PAGE_W - 260 and fsize > 60:
            fsize -= 6
            f1 = _font(fname, fsize)
        _center_text(d, (PAGE_W // 2, 760), title, f1, (18, 18, 22))
        d.text((PAGE_W // 2, 1080), "原创全彩漫画", font=_font(fname, 44), fill=(60, 60, 70), anchor="mm")
        d.text((PAGE_W // 2, 1160), "manga-forge original", font=_font(fname, 30), fill=(120, 120, 130), anchor="mm")
    d.text((PAGE_W // 2, PAGE_H - 130), "2026", font=_font("ZenAntique-Regular.ttf", 30), fill=(120, 120, 130), anchor="mm")
    return img


def make_credits(work: dict, edition: str, style: str) -> Image.Image:
    ja = edition == "ja"
    fname = "ZenAntique-Regular.ttf" if ja else "LXGWWenKai-Regular.ttf"
    img = Image.new("RGB", (PAGE_W, PAGE_H), (252, 251, 247))
    d = ImageDraw.Draw(img)
    d.rectangle((70, 70, PAGE_W - 70, PAGE_H - 70), outline=(25, 25, 25), width=3)
    tline = f"{work.get('title_jp', '')} / {work.get('title_zh', '')}"
    lines = (
        [tline, "", "作画・構成: manga-forge 制作パイプライン", "（ComfyUI + Krea2 Turbo / ローカル生成）",
         "写植・組版: プログラム自動組版（OFL フォント）", "公開ライセンス: CC0-1.0（オリジナル作品）", "", "本作はすべてオリジナル作品です。", "参考資料・既存作品の画像・キャラクターは含まれていません。", "", "2026"]
        if ja else
        [tline, "", "作画与构成：manga-forge 制作流水线", "（ComfyUI + Krea2 Turbo / 本地生成）",
         "写植与排版：程序自动排版（OFL 字体）", "发布许可：CC0-1.0（原创作品）", "", "本作全部为原创作品。", "不包含任何参考资料或既有作品的图像与角色。", "", "2026"]
    )
    f = _font(fname, 36)
    y = 360
    for ln in lines:
        if ln:
            d.text((PAGE_W // 2, y), ln, font=f, fill=(40, 40, 46), anchor="mm")
        y += 78
    return img


def make_afterword(work: dict, edition: str, style: str) -> Image.Image:
    ja = edition == "ja"
    fname = "ZenAntique-Regular.ttf" if ja else "LXGWWenKai-Regular.ttf"
    img = Image.new("RGB", (PAGE_W, PAGE_H), (252, 251, 247))
    d = ImageDraw.Draw(img)
    d.rectangle((70, 70, PAGE_W - 70, PAGE_H - 70), outline=(25, 25, 25), width=3)
    heading = "あとがき" if ja else "后记"
    d.text((PAGE_W // 2, 240), heading, font=_font(fname, 78), fill=(20, 20, 26), anchor="mm")
    d.line((PAGE_W // 2 - 120, 310, PAGE_W // 2 + 120, 310), fill=(25, 25, 25), width=3)
    text = work.get("afterword_jp" if ja else "afterword_zh") or work.get("afterword_zh" if ja else "afterword_jp") or ""
    if not text:
        text = ("最後まで読んでいただき、ありがとうございました。空の色と、誰かの記憶の話を描けて嬉しいです。"
                if ja else "感谢你读到最后。能画出关于天空的颜色与某个人的记忆的故事，我很开心。")
    f = _font(fname, 40)
    # simple vertical wrapping for JP, horizontal for ZH
    y = 420
    max_w = PAGE_W - 300
    for para in text.split("\n"):
        line = ""
        for ch in para:
            if d.textlength(line + ch, font=f) > max_w:
                d.text((150, y), line, font=f, fill=(40, 40, 46))
                line = ch
                y += 66
            else:
                line += ch
        d.text((150, y), line, font=f, fill=(40, 40, 46))
        y += 100
    d.text((PAGE_W - 150, PAGE_H - 150), "— manga-forge", font=_font(fname, 32), fill=(120, 120, 130), anchor="rm")
    return img


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    wd = Path(args.work)
    if not wd.is_absolute():
        wd = ROOT / wd
    work = json.loads((wd / "work.json").read_text(encoding="utf-8"))
    style = work.get("style", "story")
    out = wd / "book"
    out.mkdir(exist_ok=True)
    for ed in ("ja", "zh"):
        make_title(work, ed, style).save(out / f"book_title_{ed}.png", optimize=True)
        make_credits(work, ed, style).save(out / f"book_credits_{ed}.png", optimize=True)
        make_afterword(work, ed, style).save(out / f"book_afterword_{ed}.png", optimize=True)
        print("wrote book pages", ed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
