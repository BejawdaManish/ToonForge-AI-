import json

from pathlib import Path

from subtitle_ass_render_engine import (
    export_ass_file
)


root = Path(
    "outputs/subtitle_verification/styling_previews"
)

for name in (
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
):

    report = json.loads(
        (root / f"{name}_styling.json")
        .read_text(encoding="utf-8-sig")
    )

    destination = root / f"{name}.ass"

    result = export_ass_file(
        report,
        destination
    )

    print("=" * 60)
    print("STYLE:", name)

    for key, value in result.items():
        print(key.upper() + ":", value)

    print("FILE:", destination)

print("=" * 60)
print("ALL ASS FILES GENERATED")
