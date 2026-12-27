#!/usr/bin/env python3
"""Export the execLLM avatars and light/dark preview with librsvg and Pillow."""

import subprocess
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "img"
PAPER = "#F6F1E7"


def render(svg, width):
    data = subprocess.run(
        ["rsvg-convert", "--width", str(width)],
        input=svg.encode(),
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    return Image.open(BytesIO(data)).convert("RGBA")


def place(canvas, svg, x, y, width):
    mark = render(svg, width)
    canvas.paste(mark, (x - mark.width // 2, y - mark.height // 2), mark)


def export_five():
    """Keep the same five outlines across backgrounds, adjusting only the stone colors."""
    light = (OUT / "execllm-five.svg").read_text()
    colors = {
        "marble": "#F6E8D2",
        "limestone": "#CF9C6A",
        "porphyry": "#CD4453",
        "lapis": "#3876A4",
        "gold": "#F5B538",
    }
    dark = light
    for part in ElementTree.fromstring(light):
        dark = dark.replace(part.attrib["fill"], colors[part.attrib["id"]])
    (OUT / "execllm-five-dark.svg").write_text(dark)
    sheet = Image.new("RGB", (1440, 720))
    for offset, svg, background, suffix in [(0, light, PAPER, ""), (720, dark, "#222425", "-dark")]:
        avatar = Image.new("RGB", (1200, 1200), background)
        place(avatar, svg, 600, 600, 846)
        avatar.save(OUT / f"execllm-five{suffix}-avatar.png")
        sheet.paste(avatar.resize((720, 720), Image.Resampling.LANCZOS), (offset, 0))
    sheet.save(OUT / "execllm-five-preview.png")


if __name__ == "__main__":
    export_five()
