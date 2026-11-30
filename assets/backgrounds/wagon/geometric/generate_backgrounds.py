"""Build the three wagon backgrounds. Requires Python 3 and resvg-py."""

from pathlib import Path
import argparse
import random

from resvg_py import svg_to_bytes


WIDTH, HEIGHT = 960, 540
INK = "#282437"
GOLD = "#e1ad6b"
DEFS = """
<linearGradient id="sky" x2="0" y2="1">
  <stop stop-color="#666da0"/><stop offset="1" stop-color="#f6c693"/>
</linearGradient>
<linearGradient id="ground" x2="0" y2="1">
  <stop stop-color="#b77562"/><stop offset="1" stop-color="#e0aa77"/>
</linearGradient>
<linearGradient id="wood" x2="0" y2="1">
  <stop stop-color="#a26557"/><stop offset="1" stop-color="#694051"/>
</linearGradient>
<linearGradient id="frame" x2="1" y2="1">
  <stop stop-color="#694052"/><stop offset="1" stop-color="#39273c"/>
</linearGradient>
<linearGradient id="canopy" x2="0" y2="1">
  <stop stop-color="#733f6b"/><stop offset="1" stop-color="#462848"/>
</linearGradient>
<radialGradient id="lamplight">
  <stop stop-color="#fcd680" stop-opacity=".36"/>
  <stop offset="1" stop-color="#ffc76e" stop-opacity="0"/>
</radialGradient>
<clipPath id="hatch">
  <path d="M70 336V143Q70 82 135 82H825Q890 82 890 143V336Z"/>
</clipPath>
"""


def rect(x, y, w, h, fill, rx=0, stroke="none", sw=1):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def ellipse(x, y, rx, ry, fill):
    return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}"/>'


def path(d, fill, stroke="none", sw=1, opacity=1):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{opacity}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def group(body, transform):
    return f'<g transform="{transform}">{body}</g>'


def diamond(x, y, r, fill):
    return path(f"M{x} {y-r}L{x+r} {y}L{x} {y+r}L{x-r} {y}Z", fill)


def clouds(rng, horizon):
    out = []
    for x in (171, 407, 660, 850):
        y = rng.randrange(104, max(105, horizon - 43))
        out.append(f'<g opacity=".55">{rect(x, y, 64, 8, "#fae0b4", 4)}'
                   f'{rect(x + 17, y - 7, 29, 12, "#fae0b4", 6)}</g>')
    return "".join(out)


def fir(x, y, scale, foliage, light, trunk):
    body = rect(-4, -35, 8, 35, trunk, 2)
    for top, width, base in [(-81, 31, -21), (-104, 24, -46), (-125, 18, -72)]:
        body += path(f"M0 {top}L{width} {base}Q0 {base+5} {-width} {base}Z", foliage)
        body += path(f"M0 {top}L0 {base+2}L{-width} {base}Z", light, opacity=.50)
    return group(body, f"translate({x} {y}) scale({scale})")


def broadleaf(x, y, scale, foliage, shade):
    body = path("M-12 0L-7 -75L-27 -95L-20 -100L-4 -87L2 -123L10 -124L11 -80L30 -95L35 -89L14 -67L21 0Z",
                "#593a49", INK, 2)
    body += path("M-6 -4L1 -72L5 -78", "none", "#aa675d", 3, .65)
    for cx, cy, rx, ry in [(-31, -102, 35, 25), (25, -102, 38, 29), (0, -129, 46, 29)]:
        body += ellipse(cx, cy, rx, ry, foliage)
        body += path(f"M{cx-rx} {cy}Q{cx} {cy+ry*.45} {cx+rx} {cy+3}Q{cx+rx*.54} {cy+ry*1.45} {cx-rx*.48} {cy+ry*.9}Z",
                     shade, opacity=.57)
    return group(body, f"translate({x} {y}) scale({scale})")


def terrain(market, exterior=False):
    rng = random.Random(14 if market else 39)
    h = 290 if exterior else 213
    out = [rect(0, 0, WIDTH, HEIGHT, "url(#sky)"),
           ellipse(710 if market else 642, 128, 32, 32, "#f6d59a"),
           clouds(rng, h)]
    out += [path(f"M0 {h}L126 {h-104}L226 {h-41}L329 {h-83}L438 {h-28}L553 {h-112}L673 {h-49}L789 {h-95}L960 {h}V540H0Z",
                 "#777ba1"),
            path(f"M0 {h-14}Q143 {h-75} 294 {h-20}T530 {h-32}T770 {h-15}T960 {h-8}V540H0Z", "#5e7482"),
            path(f"M0 {h+10}Q130 {h-24} 239 {h+4}Q373 {h+33} 481 {h+3}T732 {h+9}T960 {h-3}V540H0Z", "#647f72")]
    for i in range(32 if exterior else 26):
        x = i * 36 + rng.randrange(-15, 14)
        scale = rng.uniform(.32, .68)
        y = h + rng.randrange(1, 36)
        out.append(fir(x, y, scale, "#496964", "#789382", "#5e535a"))
    out += [path(f"M0 {h+39}Q202 {h+21} 382 {h+44}Q549 {h+65} 744 {h+31}Q847 {h+18} 960 {h+41}V540H0Z", "#536b5e")]
    if exterior:
        for x, y, s in [(-32, 358, 2.0), (95, 333, 1.38), (784, 332, .9), (957, 361, 2.05)]:
            out.append(broadleaf(x, y, s, "#466253", "#2c4e49"))
        out.append(path("M-12 387Q126 358 286 380Q481 403 682 372Q829 350 975 357V493Q790 466 637 491Q450 520 237 484Q100 463 -12 494Z",
                        "url(#ground)", "#8d584f", 4))
        out.append(path("M-12 407Q147 378 291 402Q486 428 681 399Q814 379 960 385M-12 462Q141 424 284 452Q474 485 659 453Q813 431 962 446",
                        "none", "#804f53", 3, .40))
        for x, y in ((163, 355), (459, 374), (776, 346)):
            out.append(ellipse(x, y, 29, 6, "#3d534d"))
            out.append(path(f"M{x-23} {y}l8 -11 19 -3 14 7 5 7Z", "#7a7680", "#4a4857", 2))
            out.append(path(f"M{x-13} {y-6}l10 -5 13 5", "none", "#aaa18f", 2))
        for y in (505, 527):
            for x in range(-12, WIDTH + 20, 24):
                skew = rng.randrange(-8, 9)
                tip = y - rng.randrange(3, 15)
                out.append(path(f"M{x-14} {y+18}Q{x-17} {y} {x+skew} {tip}Q{x+2} {y+4} {x+12} {y+17}L{x+17} {y+34}H{x-17}Z",
                                rng.choice(("#344f4b", "#3e5a50", "#4c6754"))))
    elif market:
        out.append(path("M0 260Q181 244 310 253T548 252T960 254V540H0Z", "url(#ground)"))
        out.extend([stall(188, 253, .86, "#b85f64"), stall(805, 254, .84, "#706e99")])
        out.append(path("M112 275Q435 269 850 278M177 308Q426 298 811 306", "none", "#9d6058", 2, .28))
    else:
        out.extend(broadleaf(x, y, s, "#4e7566", "#355952")
                   for x, y, s in [(142, 256, .94), (771, 234, 1.07), (863, 231, 1.22)])
        out.append(path("M-8 272Q177 245 341 270Q499 288 607 259Q736 217 966 233V272Q753 248 642 281Q476 346 291 320Q160 299 -8 341Z",
                        "url(#ground)", "#91645a", 2))
        out.append(path("M2 293Q162 267 328 292Q492 317 617 276Q758 234 949 252", "none", "#a77361", 2, .65))
    return "".join(out)


def stall(x, y, s, cloth):
    out = ellipse(0, 3, 72, 9, "#ac7361")
    out += rect(-52, -56, 104, 52, "#805454", 3, "#5b4653", 3)
    out += rect(-48, -34, 96, 25, "#b48264", 2)
    for i in range(-40, 48, 24):
        out += rect(i, -42, 15, 9, "#d5a16e", 2)
    out += path("M-67 -53L-47 -83H41L66 -53Z", cloth, "#5e4456", 3)
    for i in range(-49, 32, 20):
        out += path(f"M{i} -81H{i+8}L{i*1.26+12} -54H{i*1.26}Z", "#ede0b4", opacity=.85)
    out += path("M-67 -53H66", "none", "#f1bc8b", 2)
    return group(out, f"translate({x} {y}) scale({s})")


def lantern(x, y):
    art = ellipse(0, 30, 66, 70, "url(#lamplight)")
    art += path("M0 -17V3M-14 17Q0 1 14 17Z", GOLD, INK, 3)
    art += path("M-11 17H11L9 49H-9Z", "#f8cb80", "#5b3b48", 3)
    art += path("M0 19V48M-12 50H12", "none", "#af7156", 2)
    art += ellipse(3, 31, 2, 8, "#fff1b4")
    return group(art, f"translate({x} {y})")


def jar(x, y, color):
    art = ellipse(0, 3, 14, 4, "#513341")
    art += path("M-7 -27H7V-22Q13 -18 13 -7V0Q0 6 -13 0V-7Q-13 -18 -7 -22Z", "#80617a", INK, 2)
    art += path("M-11 -12Q-6 -16 1 -12T11 -12V-2Q0 3 -11 -2Z", color)
    art += rect(-8, -30, 16, 5, GOLD, 2, INK, 1)
    art += path("M-8 -19L-9 -9", "none", "#f3c4a7", 1.5, .7)
    return group(art, f"translate({x} {y})")


def wagon(market):
    frame = ("M0 0H960V352H890V143Q890 82 825 82H135Q70 82 70 143V352H0Z")
    out = [f'<g clip-path="url(#hatch)">{terrain(market)}</g>',
           path(frame, "url(#frame)", INK, 5),
           path("M70 336V143Q70 82 135 82H825Q890 82 890 143V336", "none", "#a36a58", 13),
           path("M79 337V143Q79 91 135 91H825Q881 91 881 143V337", "none", "#ca9a67", 2),
           path("M0 0H960V21Q900 52 842 22Q725 54 606 20Q480 53 354 20Q235 54 118 22Q60 52 0 21Z",
                "url(#canopy)", "#aa687b", 2)]
    for x in (20, 920):
        out += [rect(x, 110, 21, 225, "#80546a", 9, "#422c42", 2),
                path(f"M{x+10} 145q19 28 0 50q-19 24 0 51q18 24 0 54", "none", "#b98577", 2)]
        out.extend(diamond(x + 10.5, y, 3, GOLD) for y in (127, 220, 319))
    out += [rect(244, 49, 472, 20, "#3f2d46", 10, "#996679", 2),
            path("M295 59H439M521 59H665", "none", "#c58b69", 1.5),
            diamond(480, 59, 8, GOLD),
            ellipse(480, 59, 3, 3, "#fff1ba"),
            rect(0, 335, 960, 205, "url(#wood)"),
            rect(0, 334, 960, 13, "#4b3246"),
            rect(0, 343, 960, 5, "#d29873")]
    for y in (381, 425, 480):
        out.append(path(f"M5 {y}H955", "none", "#452d41", 2, .55))
        out.append(path(f"M5 {y+3}H955", "none", "#cc8e6f", 1, .4))
    for x, y in ((130, 372), (754, 390), (225, 456), (812, 473)):
        out.append(path(f"M{x} {y}q28 -6 64 0m-19 5q20 -3 39 0", "none", "#e2a176", 1.2, .45))
    out += [path("M394 403H566Q574 403 579 410L610 468Q614 478 600 483H360Q346 478 350 468L381 410Q386 403 394 403Z",
                 "#4b465b", "#302b3f", 4),
            path("M390 413H569L599 470H361Z", "#5c5366", "#b08269", 2),
            path("M399 422L421 424L442 420M555 451L542 456L567 460", "none", "#827284", 1.5),
            rect(0, 507, 960, 33, "#422c40"),
            rect(0, 506, 960, 9, "#a8705c"),
            lantern(85, 57), lantern(875, 57),
            jar(37, 393, "#bf7787"), jar(66, 389, "#819c79"),
            jar(893, 392, "#c89466"), jar(923, 397, "#8d80af")]
    return "".join(out)


def render(out_dir, name, body):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" '
           f'viewBox="0 0 {WIDTH} {HEIGHT}"><defs>{DEFS}</defs>{body}</svg>')
    (out_dir / f"{name}.png").write_bytes(svg_to_bytes(svg_string=svg))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    render(args.output, "wagon-market", wagon(market=True))
    render(args.output, "wagon-forest-road", wagon(market=False))
    render(args.output, "gathering-road", terrain(market=False, exterior=True))


if __name__ == "__main__":
    main()
