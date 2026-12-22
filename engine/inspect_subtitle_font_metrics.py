import os

from PIL import ImageFont

fonts = [
    ("Arial Bold", "arialbd.ttf", 42),
    ("Arial Bold", "arialbd.ttf", 46),
    ("Impact", "impact.ttf", 52),
    ("Calibri Bold", "calibrib.ttf", 40)
]

samples = [
    "sir mere paapa ka gussa.",
    "lekin tumhaare nanbar kitane aae?",
    "bataao duniya mein",
    "sabase tej kya hai?"
]

for name, filename, size in fonts:

    path = os.path.join(
        os.environ["WINDIR"],
        "Fonts",
        filename
    )

    if not os.path.isfile(path):
        print("FONT MISSING:", path)
        continue

    font = ImageFont.truetype(path, size)

    print("=" * 60)
    print("FONT:", name)
    print("SIZE:", size)

    for text in samples:

        left, top, right, bottom = font.getbbox(text)

        width = right - left
        height = bottom - top

        print("TEXT:", text)
        print("WIDTH:", width)
        print("HEIGHT:", height)
        print("POP WIDTH:", round(width * 1.15, 2))

print("=" * 60)
print("FONT MEASUREMENT COMPLETE")
