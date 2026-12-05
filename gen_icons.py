"""アイコン（五線と音符）を icons/ に生成する。使い方: python gen_icons.py"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "icons"
BLUE, WHITE = (45, 69, 196), (255, 255, 255)

# 512x512 の座標
LINES_Y = [166, 211, 256, 301, 346]
HEAD = (200, 301)  # 音符の中心


def draw(size: int, inset: float = 0.0, rounded: bool = True) -> Image.Image:
    scale = 4
    image = Image.new("RGBA", (512 * scale, 512 * scale), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)
    if rounded:
        pen.rounded_rectangle((0, 0, 512 * scale - 1, 512 * scale - 1), radius=96 * scale, fill=BLUE)
    else:
        pen.rectangle((0, 0, 512 * scale, 512 * scale), fill=BLUE)

    def p(x, y):  # maskable用に中央へ縮める
        return ((256 + (x - 256) * (1 - inset)) * scale, (256 + (y - 256) * (1 - inset)) * scale)

    k = (1 - inset) * scale
    for y in LINES_Y:
        pen.line([p(72, y), p(440, y)], fill=WHITE, width=int(10 * k))
    head = Image.new("RGBA", image.size, (0, 0, 0, 0))
    cx, cy = p(*HEAD)
    ImageDraw.Draw(head).ellipse((cx - 58 * k, cy - 42 * k, cx + 58 * k, cy + 42 * k), fill=WHITE)
    image.alpha_composite(head.rotate(20, center=(cx, cy), resample=Image.BICUBIC))
    pen.line([p(251, 290), p(251, 100)], fill=WHITE, width=int(18 * k))
    pen.line([p(251, 104), p(340, 170), p(344, 232)], fill=WHITE, width=int(24 * k), joint="curve")
    return image.resize((size, size), Image.LANCZOS)


SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
<rect width="512" height="512" rx="96" fill="#2d45c4"/>
<g stroke="#fff" fill="none">
<path stroke-width="10" d="{''.join(f'M72 {y}H440' for y in LINES_Y)}"/>
<path stroke-width="18" d="M251 290V100"/>
<path stroke-width="24" stroke-linejoin="round" d="M251 104L340 170L344 232"/>
</g>
<ellipse cx="{HEAD[0]}" cy="{HEAD[1]}" rx="58" ry="42" fill="#fff" transform="rotate(-20 {HEAD[0]} {HEAD[1]})"/>
</svg>
"""


def main():
    OUT.mkdir(exist_ok=True)
    draw(192).save(OUT / "icon-192.png")
    draw(512).save(OUT / "icon-512.png")
    draw(512, inset=0.18, rounded=False).save(OUT / "icon-maskable-512.png")
    draw(180, rounded=False).save(OUT / "apple-touch-icon.png")
    (OUT / "icon.svg").write_text(SVG, encoding="utf-8")
    print("icons written")


if __name__ == "__main__":
    main()
