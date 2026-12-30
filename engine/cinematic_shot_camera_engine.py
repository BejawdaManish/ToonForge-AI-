import bpy


def create_shot_cameras(scene):

    actors = sorted(
        obj.name.removeprefix("Production_Close_")
        for obj in scene.objects
        if obj.type == "CAMERA"
        and obj.name.startswith("Production_Close_")
    )

    if not actors:
        raise RuntimeError("No character cameras found")


    cameras = {
        ("wide", None): scene.objects["Production_Wide"]
    }

    for speaker in actors:

        medium = scene.objects[
            f"Production_Close_{speaker}"
        ]

        cameras[("medium", speaker)] = medium

        for shot_type, factor in (
            ("close", 0.82),
            ("reaction", 0.88)
        ):

            name = (
                f"Production_Cinematic_{shot_type.title()}_{speaker}"
            )

            if scene.objects.get(name):
                raise RuntimeError(
                    f"Camera already exists: {name}"
                )

            camera = medium.copy()
            camera.data = medium.data.copy()

            camera.name = name
            camera.data.name = name

            scene.collection.objects.link(camera)

            camera.data.ortho_scale = (
                medium.data.ortho_scale * factor
            )

            camera.location.z += (
                medium.data.ortho_scale
                * (1.0 - factor)
                * 0.35
            )

            cameras[(shot_type, speaker)] = camera

            print(
                "CAMERA CREATED:",
                name,
                "| SCALE:",
                round(camera.data.ortho_scale, 3)
            )

    import os

    perspective = (
        os.getenv(
            "TOONFORGE_PERSPECTIVE_CAMERA", "0"
        ) == "1"
    )

    if perspective:

        for speaker in actors:

            medium = cameras[("medium", speaker)]

            for shot_type in ("ots", "side", "rear"):

                camera = medium.copy()
                camera.data = medium.data.copy()

                name = (
                    f"Production_Cinematic_"
                    f"{shot_type.title()}_{speaker}"
                )

                camera.name = name
                camera.data.name = name

                scene.collection.objects.link(camera)

                cameras[(shot_type, speaker)] = camera

    assert len(cameras) == (
        1 + len(actors) * (6 if perspective else 3)
    )

    return cameras


def apply_shot_plan(scene, plan, cameras):

    for marker in list(scene.timeline_markers):

        if marker.camera:
            scene.timeline_markers.remove(marker)

    for index, shot in enumerate(plan):

        camera = cameras[
            (shot["shot_type"], shot["speaker"])
        ]

        marker = scene.timeline_markers.new(
            f"Shot_{index:02d}_{shot['shot_type']}",
            frame=shot["frame"]
        )

        marker.camera = camera

    scene.frame_set(scene.frame_start)

    scene.camera = cameras[("wide", None)]

    bpy.context.view_layer.update()
