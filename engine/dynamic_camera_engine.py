def apply_camera_push_in(
    camera,
    start_frame,
    end_frame,
    strength=0.08
):

    if camera.data.type != "ORTHO":
        raise ValueError("Orthographic camera required")

    if end_frame <= start_frame:
        raise ValueError("Invalid frame range")

    if not 0 <= strength <= 0.15:
        raise ValueError("Invalid zoom strength")

    original_scale = camera.data.ortho_scale

    camera.data.keyframe_insert(
        data_path="ortho_scale",
        frame=start_frame
    )

    camera.data.ortho_scale = (
        original_scale * (1.0 - strength)
    )

    camera.data.keyframe_insert(
        data_path="ortho_scale",
        frame=end_frame
    )

    camera.data.ortho_scale = original_scale

    print("CAMERA:", camera.name)
    print("START FRAME:", start_frame)
    print("END FRAME:", end_frame)
    print("INITIAL SCALE:", original_scale)
    print("FINAL SCALE:", original_scale * (1.0 - strength))

    return {
        "camera": camera.name,
        "start_frame": start_frame,
        "end_frame": end_frame,
        "initial_scale": original_scale,
        "final_scale": original_scale * (1.0 - strength),
        "strength": strength
    }
