# Fonts

The fonts are **not committed** to this repository (keep the repo lightweight);
download them into this `fonts/` folder with the script below. All are SIL Open Font License 1.1.

```powershell
$base = "https://raw.githubusercontent.com/google/fonts/main/ofl"
$files = @{
  "YujiSyuku-Regular.ttf"     = "$base/yujisyuku/YujiSyuku-Regular.ttf"
  "ZenAntique-Regular.ttf"    = "$base/zenantique/ZenAntique-Regular.ttf"
  "ZenMaruGothic-Bold.ttf"    = "$base/zenmarugothic/ZenMaruGothic-Bold.ttf"
  "KaiseiDecol-Bold.ttf"      = "$base/kaiseidecol/KaiseiDecol-Bold.ttf"
  "MochiyPopOne-Regular.ttf"  = "$base/mochiypopone/MochiyPopOne-Regular.ttf"
  "ZCOOLKuaiLe-Regular.ttf"   = "$base/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf"
  "NotoSerifJP-VF.ttf"        = "$base/notoserifjp/NotoSerifJP%5Bwght%5D.ttf"
  "NotoSerifSC-VF.ttf"        = "$base/notoserifsc/NotoSerifSC%5Bwght%5D.ttf"
  "MaShanZheng-Regular.ttf"   = "$base/mashanzheng/MaShanZheng-Regular.ttf"
}
foreach ($k in $files.Keys) { curl.exe -L -o "fonts\$k" $files[$k] }
curl.exe -L -o "fonts\LXGWWenKai-Regular.ttf" "https://github.com/lxgw/LxgwWenKai/releases/download/v1.520/LXGWWenKai-Regular.ttf"
```

If GitHub is slow, use the local proxy: add `--proxy http://127.0.0.1:7897` to curl.

| Font | Role |
|---|---|
| ZenAntique | JP dialogue (story works) |
| ZenMaruGothic-Bold | JP dialogue (4-koma) |
| YujiSyuku | JP SFX (story works) |
| MochiyPopOne | JP SFX (4-koma) |
| LXGWWenKai | ZH dialogue (all works) |
| MaShanZheng | ZH SFX (story works) |
| ZCOOLKuaiLe | ZH SFX (4-koma) |
| NotoSerifJP / NotoSerifSC / KaiseiDecol | fallbacks |
