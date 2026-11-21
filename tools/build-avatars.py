# -*- coding: utf-8 -*-
"""Build the demo avatars from openly licensed photographs.

Run once; the results are committed into `frontend/public/avatars/` so the app
never fetches an avatar at runtime. That matters because offline resilience is
one of the demonstrated quality attributes — a CDN avatar would break it.

Licences:
  * Pexels — Pexels License: free to use, no attribution required
  * StockSnap — CC0
  * Openverse — the aggregated licence shown per item

The people in these photographs are not the people the accounts describe. They
are stock portraits standing in for learner records in a prototype; a real
deployment would use photographs supplied by the school with family consent.
"""
from __future__ import annotations

import io
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120 Safari/537.36"
)
OUT = Path("frontend/public/avatars")
SIZE = 512

PEXELS = (
    "https://images.pexels.com/photos/{pid}/pexels-photo-{pid}.jpeg"
    "?auto=compress&cs=tinysrgb&w=1600"
)

PEOPLE = [
    {
        "slug": "child-1",
        "name": "Adi",
        "source": PEXELS.format(pid=34187944),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/34187944/",
        "anchor": 0.10,
    },
    {
        "slug": "child-2",
        "name": "Mei Ling",
        "source": PEXELS.format(pid=36963586),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/36963586/",
        "anchor": 0.04,
    },
    {
        "slug": "child-3",
        "name": "Farah",
        "source": PEXELS.format(pid=32205100),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/32205100/",
        # explicit face box: the subject is off-centre, so an anchor crop
        # framed her shoulder instead of her face
        "box": (0.35, 0.10, 0.72, 0.62),
    },
    {
        "slug": "child-4",
        "name": "Daniel",
        "source": PEXELS.format(pid=35816493),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/35816493/",
        "anchor": 0.06,
    },
    {
        "slug": "child-5",
        "name": "Kavitha",
        "source": PEXELS.format(pid=30076946),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/30076946/",
        "anchor": 0.02,
    },
    {
        "slug": "child-6",
        "name": "Zhi Hao",
        "source": PEXELS.format(pid=34930875),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/34930875/",
        "box": (0.42, 0.22, 0.90, 0.68),
    },
    {
        "slug": "teacher",
        "name": "Cikgu Nurul",
        "source": PEXELS.format(pid=38102564),
        "licence": "Pexels License",
        "page": "https://www.pexels.com/photo/38102564/",
        "box": (0.40, 0.28, 0.86, 0.56),
    },
]


def fetch(url: str) -> Image.Image:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=40) as resp:
        return Image.open(io.BytesIO(resp.read())).convert("RGB")


def square(img: Image.Image, anchor: float = 0.0,
           box: tuple[float, float, float, float] | None = None) -> Image.Image:
    """Crop to a square.

    ``box`` is a normalised face region and wins when the subject is not
    centred; otherwise ``anchor`` slides a full-width square up or down.
    """
    w, h = img.size
    if box is not None:
        x0, y0, x1, y1 = (
            int(box[0] * w),
            int(box[1] * h),
            int(box[2] * w),
            int(box[3] * h),
        )
        region = img.crop((x0, y0, x1, y1))
        rw, rh = region.size
        side = min(rw, rh)
        left = (rw - side) // 2
        top = (rh - side) // 2
        region = region.crop((left, top, left + side, top + side))
        return region.resize((SIZE, SIZE), Image.LANCZOS)

    side = min(w, h)
    top = int((h - side) * anchor)
    left = (w - side) // 2
    return img.crop((left, top, left + side, top + side)).resize(
        (SIZE, SIZE), Image.LANCZOS
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tiles = []

    for person in PEOPLE:
        print(f"{person['slug']:9s} {person['name']}")
        img = fetch(person["source"])
        print(f"          source {img.size[0]}x{img.size[1]}")
        avatar = square(img, person.get("anchor", 0.0), person.get("box"))
        path = OUT / f"{person['slug']}.jpg"
        avatar.save(path, "JPEG", quality=86, optimize=True, progressive=True)
        print(f"          -> {path} ({path.stat().st_size // 1024} kB)")
        tiles.append((person["name"], avatar))

    # contact sheet so the cast can be checked at a glance
    cell = 200
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 18)), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for i, (name, img) in enumerate(tiles):
        x = (i % cols) * cell
        y = (i // cols) * (cell + 18)
        sheet.paste(img.resize((cell, cell), Image.LANCZOS), (x, y))
        draw.text((x + 6, y + cell + 3), name, fill=(255, 255, 255))
    sheet.save("avatar-cast.png")
    print("\ncontact sheet -> avatar-cast.png")

    lines = [
        "# Avatar credits",
        "",
        "The demo accounts use stock portraits. **The people in these photographs",
        "are not the people the accounts describe.** A real deployment would use",
        "photographs supplied by the school with the consent of each family.",
        "",
        "Files are committed into this folder so the app never loads an avatar",
        "over the network — offline resilience is one of the demonstrated",
        "quality attributes.",
        "",
        "| Account | File | Licence | Source |",
        "|---|---|---|---|",
    ]
    for p in PEOPLE:
        lines.append(
            f"| {p['name']} | `{p['slug']}.jpg` | {p['licence']} | {p['page']} |"
        )
    lines += [
        "",
        "Pexels License: https://www.pexels.com/license/",
        "StockSnap CC0: https://stocksnap.io/license",
        "",
    ]
    (OUT / "CREDITS.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"credits -> {OUT / 'CREDITS.md'}")


if __name__ == "__main__":
    main()
