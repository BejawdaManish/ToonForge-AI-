import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

source = ROOT / "engine/head_motion_engine.py"
target = ROOT / "engine/universal_head_motion_library.py"

if target.exists():
    raise RuntimeError("Target already exists")

tree = ast.parse(
    source.read_text(encoding="utf-8-sig")
)

names = [
    "smooth",
    "talking",
    "confused",
    "angry",
    "happy",
    "surprised",
    "sad",
    "idle",
    "listen_neutral",
    "listen_confused",
    "listen_defensive",
    "listen_happy",
    "listen_surprised",
    "listen_sad"
]

functions = {
    node.name: node
    for node in tree.body
    if isinstance(node, ast.FunctionDef)
}

parts = ["import math", ""]

for name in names:

    if name not in functions:
        raise RuntimeError(
            f"Missing function: {name}"
        )

    parts.append(
        ast.unparse(functions[name])
    )

    parts.append("")

    print("EXTRACTED:", name)

parts.append("MOTIONS = {")

for name in names[1:]:

    parts.append(
        f'    "{name}": {name},'
    )

parts.extend([
    '    "neutral": talking,',
    "}",
    "",
    "LISTENER_REACTIONS = {",
    '    "neutral": "listen_neutral",',
    '    "confused": "listen_confused",',
    '    "angry": "listen_defensive",',
    '    "happy": "listen_happy",',
    '    "surprised": "listen_surprised",',
    '    "sad": "listen_sad"',
    "}",
    "",
    "",
    "def evaluate_motion(name, t, intensity=1.0):",
    "",
    "    if name not in MOTIONS:",
    "        raise ValueError(f'Unknown motion: {name}')",
    "",
    "    if not math.isfinite(t) or not math.isfinite(intensity):",
    "        raise ValueError('Invalid motion input')",
    "",
    "    if t < 0:",
    "        raise ValueError('Negative motion time')",
    "",
    "    intensity = max(0.0, min(2.0, intensity))",
    "",
    "    rotation = MOTIONS[name](t)",
    "",
    "    return tuple(v * intensity for v in rotation)",
    "",
    "",
    "def blend_motion(name, local_time, global_time, weight):",
    "",
    "    if not math.isfinite(weight):",
    "        raise ValueError('Invalid blend weight')",
    "",
    "    weight = smooth(weight)",
    "",
    "    base = evaluate_motion('idle', global_time)",
    "    target = evaluate_motion(name, local_time)",
    "",
    "    return tuple(",
    "        a * (1.0 - weight) + b * weight",
    "        for a, b in zip(base, target)",
    "    )",
    ""
])

generated = "\n".join(parts)

compile(generated, str(target), "exec")

target.write_text(
    generated,
    encoding="utf-8"
)

print("\nMOTIONS EXTRACTED:", len(names) - 1)
print("UTILITY FUNCTIONS: 1")
print("OUTPUT:", target)
print("TOONFORGE HEAD MOTION LIBRARY SUCCESS")
