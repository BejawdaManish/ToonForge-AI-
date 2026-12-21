from environment_registry import (
    load_environments,
    get_environment
)

environments = load_environments()

print("=" * 65)
print("TOONFORGE STUDIO ENVIRONMENT REGISTRY")
print("=" * 65)

for environment in environments:

    print(
        environment["id"],
        "| CATEGORY:", environment["category"],
        "| PREVIEW:", environment["preview_available"]
    )

assert len(environments) == 8

assert len({
    environment["id"]
    for environment in environments
}) == 8

assert all(
    environment["preview_available"]
    for environment in environments
)

assert get_environment("classroom")["name"] == "Classroom"

try:
    get_environment("invalid_environment")
except ValueError:
    print("INVALID ENVIRONMENT VALIDATION: PASSED")
else:
    raise AssertionError("Invalid environment accepted")

print("=" * 65)
print("TOTAL ENVIRONMENTS:", len(environments))
print("AVAILABLE PREVIEWS:", sum(
    environment["preview_available"]
    for environment in environments
))
print("TOONFORGE ENVIRONMENT REGISTRY SUCCESS")
