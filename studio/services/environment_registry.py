from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PREVIEW_DIR = ROOT / "outputs" / "environments"

ENVIRONMENT_DATA = {
    "classroom": {
        "name": "Classroom",
        "description": "Blackboard, desks, chairs and books",
        "category": "Indoor"
    },
    "living_room": {
        "name": "Living Room",
        "description": "Sofa, television, windows and furniture",
        "category": "Indoor"
    },
    "gaming_room": {
        "name": "Gaming Room",
        "description": "Gaming computers, monitors and RGB lighting",
        "category": "Indoor"
    },
    "office": {
        "name": "Office",
        "description": "Workstations, computers and cabinets",
        "category": "Indoor"
    },
    "park": {
        "name": "Park",
        "description": "Trees, benches and walking paths",
        "category": "Outdoor"
    },
    "street": {
        "name": "Street",
        "description": "Buildings, roads and street lights",
        "category": "Outdoor"
    },
    "restaurant": {
        "name": "Restaurant",
        "description": "Dining tables, food and service counter",
        "category": "Indoor"
    },
    "bedroom": {
        "name": "Bedroom",
        "description": "Bed, wardrobe and bedside furniture",
        "category": "Indoor"
    }
}


def load_environments():

    environments = []

    for environment_id, data in ENVIRONMENT_DATA.items():

        preview = PREVIEW_DIR / f"{environment_id}_preview.png"

        environments.append({
            "id": environment_id,
            "name": data["name"],
            "description": data["description"],
            "category": data["category"],
            "preview": str(preview),
            "preview_available": preview.is_file()
        })

    return environments


def get_environment(environment_id):

    for environment in load_environments():

        if environment["id"] == environment_id:
            return environment

    raise ValueError(
        f"Unsupported environment: {environment_id}"
    )
