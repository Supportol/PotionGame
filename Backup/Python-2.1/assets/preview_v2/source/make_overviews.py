from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONT = ImageFont.load_default(size=22)


def sheet(name, paths, columns, cell_size, background=(29, 25, 42)):
    cw, ch = cell_size
    rows = (len(paths) + columns - 1) // columns
    image = Image.new("RGB", (columns * cw, rows * ch), background)
    draw = ImageDraw.Draw(image)
    for i, path in enumerate(paths):
        x, y = (i % columns) * cw, (i // columns) * ch
        asset = Image.open(path).convert("RGBA")
        thumb = ImageOps.contain(asset, (cw - 34, ch - 65), Image.Resampling.LANCZOS)
        tx, ty = x + (cw - thumb.width) // 2, y + 12 + (ch - 55 - thumb.height) // 2
        image.paste(thumb, (tx, ty), thumb)
        label = path.stem.replace("_", " ")
        box = draw.textbbox((0, 0), label, font=FONT)
        draw.text((x + (cw - (box[2] - box[0])) / 2, y + ch - 38), label, font=FONT, fill=(239, 220, 183))
    image.save(ROOT / name, quality=94)


sheet("potions_overview.png", sorted((ROOT / "potions").glob("*.png")), 3, (400, 520))
sheet("clients_overview.png", sorted((ROOT / "clients").glob("*.png")), 3, (400, 520))
other = []
for folder in ("menus", "ui", "effects"):
    other.extend(sorted((ROOT / folder).glob("*.png")))
sheet("interface_overview.jpg", other, 2, (600, 400))
print("Обзорные листы готовы")
