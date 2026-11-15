import json, os, sys
from PIL import Image, ImageDraw, ImageFont
m = json.load(open("cand/meta.json"))
ids = [k for k, v in m.items() if v]
W, H = 260, 170
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 15)
per = 14
os.makedirs("sheets", exist_ok=True)
for si in range(0, len(ids), per):
    chunk = ids[si:si + per]
    img = Image.new("RGB", (150 + 3 * (W + 6), len(chunk) * (H + 6)), "white")
    d = ImageDraw.Draw(img)
    for r, sid in enumerate(chunk):
        y = r * (H + 6)
        d.text((6, y + 70), sid, fill="black", font=font)
        for c, cand in enumerate(m[sid][:3]):
            try:
                t = Image.open(cand["file"]).convert("RGB"); t.thumbnail((W, H))
                img.paste(t, (150 + c * (W + 6), y))
                d.text((152 + c * (W + 6), y + 2), str(c), fill="yellow", font=font)
            except Exception as e:
                pass
    fn = f"sheets/s{si // per}.jpg"; img.save(fn, quality=70); print(fn, chunk)
