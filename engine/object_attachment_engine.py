import bpy


class ObjectAttachmentEngine:

    PROFILE_VERSION = 1
    TOLERANCE = .00001

    @staticmethod
    def matrix_error(first, second):

        return max(
            abs(first[r][c] - second[r][c])
            for r in range(4)
            for c in range(4)
        )

    @classmethod
    def attach(cls, obj, palm):

        if obj.type != "MESH":
            raise ValueError("Expected mesh object")

        if obj == palm:
            raise ValueError("Invalid attachment target")

        if obj.parent is not None:
            raise ValueError("Object already parented")

        if obj.constraints or obj.animation_data:
            raise ValueError("Unsupported animated object")

        if "AdvancedHand_Palm" not in palm.name:
            raise ValueError("Invalid palm")

        ancestor = palm

        while ancestor is not None:

            if ancestor == obj:
                raise ValueError("Circular attachment")

            ancestor = ancestor.parent

        if obj.get("toonforge_attached", False):
            raise ValueError("Object already attached")

        bpy.context.view_layer.update()

        original = obj.matrix_world.copy()
        original_inverse = obj.matrix_parent_inverse.copy()

        try:

            obj.parent = palm

            obj.matrix_parent_inverse = (
                palm.matrix_world.inverted()
            )

            obj.matrix_world = original

            bpy.context.view_layer.update()

            error = cls.matrix_error(
                obj.matrix_world,
                original
            )

            if error > cls.TOLERANCE:

                raise RuntimeError(
                    "Attachment transformation changed"
                )

            obj["toonforge_attached"] = True
            obj["toonforge_attachment_target"] = palm.name

            return {
                "profile_version": cls.PROFILE_VERSION,
                "object": obj.name,
                "parent": palm.name,
                "attached": True,
                "transformation_error": error,
                "failed": 0
            }

        except Exception:

            obj.parent = None
            obj.matrix_parent_inverse = original_inverse
            obj.matrix_world = original

            for key in (
                "toonforge_attached",
                "toonforge_attachment_target"
            ):

                if key in obj:
                    del obj[key]

            bpy.context.view_layer.update()

            raise

    @classmethod
    def release(cls, obj):

        if not obj.get("toonforge_attached", False):

            raise ValueError("Object is not attached")

        if obj.parent is None:

            raise RuntimeError("Missing attachment parent")

        if obj.constraints or obj.animation_data:

            raise ValueError("Unsupported animated object")

        bpy.context.view_layer.update()

        parent = obj.parent

        if obj.get("toonforge_attachment_target") != parent.name:

            raise RuntimeError("Attachment target mismatch")

        original = obj.matrix_world.copy()

        original_inverse = (
            obj.matrix_parent_inverse.copy()
        )

        try:

            obj.parent = None
            obj.matrix_parent_inverse.identity()
            obj.matrix_world = original

            bpy.context.view_layer.update()

            error = cls.matrix_error(
                obj.matrix_world,
                original
            )

            if error > cls.TOLERANCE:

                raise RuntimeError(
                    "Release transformation changed"
                )

            del obj["toonforge_attached"]
            del obj["toonforge_attachment_target"]

            return {
                "profile_version": cls.PROFILE_VERSION,
                "object": obj.name,
                "previous_parent": parent.name,
                "attached": False,
                "transformation_error": error,
                "failed": 0
            }

        except Exception:

            obj.parent = parent

            obj.matrix_parent_inverse = original_inverse

            obj.matrix_world = original

            obj["toonforge_attached"] = True

            obj["toonforge_attachment_target"] = parent.name

            bpy.context.view_layer.update()

            raise
