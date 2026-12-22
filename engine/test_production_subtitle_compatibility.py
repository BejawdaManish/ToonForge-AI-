from pathlib import Path

from unified_presentation_timing_engine import read_json

from subtitle_report_validator import validate_subtitle_report

episode = Path("outputs/episodes/009_repaired")

story = read_json(episode / "story.json")

report = read_json(
    Path("outputs/subtitle_verification/episode_009_unified_subtitle_report.json")
)

result = validate_subtitle_report(
    story,
    report,
    "hi"
)

assert result is True

assert len(report["entries"]) == len(story["dialogue"])

assert report["production_ready"] is False

print("=" * 65)
print("PRODUCTION SUBTITLE COMPATIBILITY")
print("=" * 65)
print("LEGACY VALIDATOR:", result)
print("DIALOGUE COUNT:", len(report["entries"]))
print("NESTED SEGMENTS:", report["summary"]["total_segments"])
print("PRODUCTION_READY:", report["production_ready"])
print("PRODUCTION SUBTITLE COMPATIBILITY SUCCESS")
