import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

source = ROOT / "engine/gesture_engine.py"
target = ROOT / "engine/universal_gesture_library.py"

if target.exists():
    raise RuntimeError("Target already exists")

code = source.read_text(encoding="utf-8-sig")
tree = ast.parse(code)

names = [
    "reset_pose",
    "talking",
    "angry",
    "confused",
    "happy",
    "surprised",
    "sad",
    "idle",
    "listen_neutral",
    "listen_confused",
    "listen_surprised",
    "listen_defensive",
    "listen_happy",
    "listen_sad"
]

functions = {
    node.name: node
    for node in tree.body
    if isinstance(node, ast.FunctionDef)
}

parts = [
    "import math",
    "",
    "from gesture_scaling_engine import (",
    "    calculate_gesture_scales,",
    "    apply_adaptive_scaling",
    ")",
    "",
    "",
    "class UniversalGestureLibrary:",
    "",
    "    def __init__(self, rig, proportions):",
    "        self.arms = rig['arms']",
    "        self.elbows = rig['elbows']",
    "        self.hands = rig['hands']",
    "        self.controls = rig['controls']",
    "        self.rig = rig",
    "        self.scales = calculate_gesture_scales(proportions)",
    ""
]

class ConvertToMethod(ast.NodeTransformer):

    def visit_Name(self, node):

        if node.id in {
            "arms", "elbows", "hands", "controls"
        }:

            return ast.copy_location(
                ast.Attribute(
                    value=ast.Name(
                        id="self",
                        ctx=ast.Load()
                    ),
                    attr=node.id,
                    ctx=node.ctx
                ),
                node
            )

        if node.id in names:

            return ast.copy_location(
                ast.Attribute(
                    value=ast.Name(
                        id="self",
                        ctx=ast.Load()
                    ),
                    attr=node.id,
                    ctx=node.ctx
                ),
                node
            )

        return node


for name in names:

    if name not in functions:
        raise RuntimeError(
            f"Missing function: {name}"
        )

    node = functions[name]

    node.args.args.insert(
        0, ast.arg(arg="self")
    )

    node = ConvertToMethod().visit(node)

    ast.fix_missing_locations(node)

    method = ast.unparse(node)

    parts.extend(
        "    " + line
        for line in method.splitlines()
    )

    parts.append("")

    print("EXTRACTED:", name)


parts.extend([
    "    def apply(self, gesture, t, strength=1.0, adaptive=True):",
    "        allowed = " + repr(names[1:]),
    "",
    "        if gesture not in allowed:",
    "            raise ValueError(f'Unknown gesture: {gesture}')",
    "",
    "        if not math.isfinite(t) or not math.isfinite(strength):",
    "            raise ValueError('Invalid gesture input')",
    "",
    "        strength = max(0.0, min(1.0, strength))",
    "",
    "        self.reset_pose()",
    "",
    "        getattr(self, gesture)(t, strength)",
    "",
    "        if adaptive:",
    "            apply_adaptive_scaling(self.rig, self.scales)",
    "",
    "        return self.controls",
    ""
])

generated = "\n".join(parts)

compile(generated, str(target), "exec")

target.write_text(
    generated,
    encoding="utf-8"
)

print("\nGESTURES EXTRACTED:", len(names) - 1)
print("UTILITY FUNCTIONS: 1")
print("OUTPUT:", target)
print("TOONFORGE UNIVERSAL GESTURE LIBRARY SUCCESS")
