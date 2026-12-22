import sys

sys.path.insert(0, "studio")
sys.path.insert(0, "engine")

from services.production_retry import get_original_settings
from production_config import ProductionConfig
from production_checkpoint_engine import stage_commands

styles = [
    "classic",
    "karaoke",
    "speaker",
    "viral",
    "cinematic"
]

base = [
    "--episode", "style_test",
    "--language", "hi",
    "--voice-backend", "indic-parler",
    "--threads", "8",
    "--model", "qwen2.5:7b"
]

for style in styles:

    settings = get_original_settings(
        base + ["--subtitle-style", style]
    )

    assert settings["subtitle_style"] == style

    config = ProductionConfig(
        episode_id="style_test",
        language="hi",
        voice_backend="indic-parler",
        subtitle_style=style
    )

    command = stage_commands(config, "Test")["subtitle"]

    index = command.index("--subtitle-style")

    assert command[index + 1] == style

    print(f"PASS: {style.upper()}")

assert get_original_settings(base)["subtitle_style"] == "viral"

print("PASS: Legacy default")
print("TOTAL TESTS: 6")
print("SUBTITLE STYLE PROPAGATION SUCCESS")
