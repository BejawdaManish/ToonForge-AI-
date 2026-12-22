import sys
import json
from pathlib import Path

sys.path.insert(0, "engine")

from speech_verification_engine import SpeechVerificationEngine
from subtitle_audio_provenance_engine import verify_bound_dialogue

episode = Path("outputs/episodes/009_repaired")

dialogue = {
    "index": 1,
    "speaker": "B",
    "text": "सर मेरे पापा का गुस्सा।"
}

verifier = SpeechVerificationEngine(cpu_threads=4)

result = verify_bound_dialogue(
    verifier,
    episode / "audio/line_1.wav",
    dialogue,
    language="hi"
)

print(json.dumps(
    result,
    ensure_ascii=False,
    indent=4
))

print("AUDIO IDENTITY:", result["audio_identity_verified"])
print("EXACT MATCH:", result["exact_match"])
print("REVIEW REQUIRED:", result["review_required"])
print("AUDIO SHA256:", result["audio_sha256"])
