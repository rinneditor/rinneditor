"""Render the profile equalizer from the daily levels in profile-green.svg."""

from math import cos, exp, pi, sin, sqrt
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
WEEKS, FRAMES = 52, 75
# Match the night sky, purple rooftops, sunset and lit windows in merry.gif.
PALETTE = [
    "101830", "272e56", "373961", "454478", "5a518d", "705c9e",
    "8563a7", "9c68a5", "b56ea1", "ca779a", "df8095", "f08f90",
    "ff9f86", "ffb689", "ffce96", "ffe1a4", "ffefb6",
]
RGB = [byte for color in PALETTE for byte in bytes.fromhex(color)]


def weekly_activity(source):
    # The 3D chart emits the top of each daily block in chronological order.
    root = ElementTree.parse(source).getroot()
    levels = [
        int(name.removeprefix("cont-top-"))
        for node in root.iter("{http://www.w3.org/2000/svg}rect")
        for name in node.get("class", "").split()
        if name.startswith("cont-top-")
    ]
    if not 364 <= len(levels) <= 371 or not all(0 <= n <= 4 for n in levels):
        raise ValueError("Unexpected daily levels in the 3D contribution chart")
    days = levels[-7 * WEEKS:]
    return [sum(days[i:i+7]) for i in range(0, len(days), 7)]


def level(column, frame, activity):
    # All phases complete whole cycles in six seconds. The travelling bands
    # are decorative; the weekly activity biases their height.
    t = 2 * pi * frame / FRAMES
    x = column / (WEEKS - 1)
    envelope = 0.32 + 0.68 * sin(pi * x) ** 0.65
    bass = (0.5 + 0.5 * cos(10*t - 3*x)) ** 3
    bands = sum(exp(-((x - center) / width) ** 2) for center, width in [
        (0.21 + 0.12*sin(t), 0.092),
        (0.49 + 0.10*cos(2*t + 1), 0.095),
        (0.77 + 0.10*sin(2*t), 0.083),
    ])
    ripple = sin(41*x - 3*t) + 0.7 * cos(77*x + 5*t)
    flicker = sin(17*column + (6 + column % 5)*t)
    pulse = 5.5*bands + 2.8*bass + 1.45*ripple + 1.3*flicker
    idle = 2 + envelope * (0.5 + 0.46*pulse)
    boost = 1 + envelope * (1.8 + 0.54*pulse)
    return max(1, min(15, round(idle + activity*boost)))


def render(weeks, output):
    # Use a fixed scale so a single quiet week cannot become a full-strength
    # peak simply because the rest of the year was empty.
    activity = [sqrt(min(score / 12, 1)) for score in weeks]
    heights = [
        [level(i, f, strength) for i, strength in enumerate(activity)]
        for f in range(FRAMES)
    ]
    frames = []
    for f, values in enumerate(heights):
        image = Image.new("P", (966, 148))
        image.putpalette(RGB)
        draw = ImageDraw.Draw(image)
        for i, value in enumerate(values):
            x = 43 + i * 17
            # A fading reflection and a peak indicator with a slower release.
            for j in range(3):
                y = 117 + 6*j
                draw.rectangle((x, y, x+12, y+2), max(0, (value+2)//4 - j))
            for j in range(value):
                y = 108 - j*6
                draw.rectangle((x, y, x+12, y+3), j+2)
            cap = max(heights[f-k][i] - k//3 for k in range(10))
            y = 106 - cap*6
            draw.rectangle((x, y, x+12, y+1), 16)
        frames.append(image)
    frames[0].save(output, save_all=True, append_images=frames[1:],
                   duration=80, loop=0, disposal=1, optimize=False)


if __name__ == "__main__":
    scores = weekly_activity(ROOT / "profile-3d-contrib/profile-green.svg")
    render(scores, ROOT / "image/spectrum.gif")
