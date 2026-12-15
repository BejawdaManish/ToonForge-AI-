
import bpy

rig = bpy.data.objects["ToonForge_Rig"]
scene = bpy.context.scene
print("Original pose mode:", rig.data.pose_position)

rig.data.pose_position = "POSE"

bpy.context.view_layer.update()

print("Updated pose mode:", rig.data.pose_position)

print("=" * 60)
print("TOONFORGE IK DIAGNOSTICS")
print("=" * 60)

for frame in [1, 60, 70, 80, 90, 100, 120]:

    scene.frame_set(frame)
    bpy.context.view_layer.update()

    foot = rig.pose.bones["Left_Foot_IK"]
    knee = rig.pose.bones["Left_Shin"]
    arm = rig.pose.bones["Left_Upper_Arm"]

    print(f"\nFRAME: {frame}")

    print("Foot IK:", tuple(round(v, 4) for v in foot.location))
    print("Knee:", tuple(round(v, 4) for v in knee.head))
    print("Arm:", tuple(round(v, 4) for v in arm.rotation_euler))

    body = bpy.data.objects["Body"]

    print("Body:", tuple(round(v, 4) for v in body.matrix_world.translation))

print("=" * 60)
print("DIAGNOSTICS COMPLETE")
print("=" * 60)
