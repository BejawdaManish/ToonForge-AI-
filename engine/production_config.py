
import re
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ENVIRONMENTS = (
    "living_room",
    "classroom",
    "street",
    "park",
    "office",
    "restaurant",
    "bedroom",
    "gaming_room"
)

SUPPORTED_LANGUAGES = ("en", "hi")
SUPPORTED_VOICE_BACKENDS = ("piper", "indic-parler", "kokoro")


@dataclass(frozen=True)
class ProductionConfig:

    episode_id: str
    language: str = "en"
    vertical: bool = True
    fps: int = 30
    sample_rate: int = 24000
    threads: int = 8
    expressive: bool = True
    preview: bool = False
    model: str = "qwen2.5:7b"
    voice_backend: str = "piper"
    subtitle_style: str = "viral"

    def __post_init__(self):

        if self.subtitle_style not in ("classic", "karaoke", "speaker", "viral", "cinematic"):
            raise ValueError("Invalid subtitle style")

        if not re.fullmatch(
            r"[A-Za-z0-9_-]{1,64}", self.episode_id
        ):
            raise ValueError("Invalid episode ID")

        if self.language not in SUPPORTED_LANGUAGES:
            raise ValueError("Unsupported language")

        if self.voice_backend not in SUPPORTED_VOICE_BACKENDS:
            raise ValueError("Unsupported voice backend")

        if self.voice_backend == "kokoro" and self.language != "en":
            raise ValueError("Kokoro currently supports English production only")

        if self.fps != 30:
            raise ValueError("Currently only 30 FPS is supported")

        if self.sample_rate != 24000:
            raise ValueError("Expected 24000 Hz audio")

        if self.threads < 1:
            raise ValueError("Invalid thread count")

    @property
    def root(self):
        return ROOT / "outputs" / "episodes" / self.episode_id

    @property
    def story(self):
        return self.root / "story.json"

    @property
    def cast(self):
        return self.root / "cast_manifest.json"

    @property
    def voices(self):
        return self.root / "voices"

    @property
    def audio(self):
        return self.root / "audio"

    @property
    def animation(self):
        return self.root / "animation"

    @property
    def scenes(self):
        return self.root / "scenes"

    @property
    def frames(self):
        return self.root / "frames"

    @property
    def subtitles(self):
        return self.root / "subtitles"

    @property
    def renders(self):
        return self.root / "renders"

    @property
    def reports(self):
        return self.root / "reports"

    @property
    def final_video(self):
        return self.root / "final.mp4"

    @property
    def resolution(self):
        return (720, 1280) if self.vertical else (1280, 720)

    @property
    def parler_python(self):
        configured = os.environ.get("TOONFORGE_PARLER_PYTHON")

        if configured:
            return Path(configured)

        return (
            ROOT / "venv_parler312"
            / "Scripts" / "python.exe"
        )

    @property
    def kokoro_python(self):
        return Path(os.environ.get(
            "TOONFORGE_KOKORO_PYTHON",
            str(ROOT.parent / "ToonForge-AI" /
                "venv_kokoro312" / "Scripts" / "python.exe")
        ))

    @property
    def kokoro_models(self):
        return Path(os.environ.get(
            "TOONFORGE_KOKORO_MODELS",
            str(ROOT.parent / "ToonForge-AI" / "kokoro_models")
        ))

    def prepare(self):

        directories = (
            self.root,
            self.voices,
            self.audio,
            self.animation,
            self.scenes,
            self.frames,
            self.subtitles,
            self.renders,
            self.reports
        )

        for directory in directories:
            directory.mkdir(
                parents=True,
                exist_ok=True
            )

        return self
