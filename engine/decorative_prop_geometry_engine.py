import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)


class DecorativePropGeometryEngine:

    PROFILES = {
        "book": (.24, .18, .055),
        "notebook": (.25, .19, .035),
        "pencil": (.18, .025, .025),
        "eraser": (.065, .04, .025),
        "magazine": (.28, .21, .025),
        "cup": (.12, .12, .14),
        "plant": (.20, .20, .32),
        "vase": (.15, .15, .23),
        "clock": (.16, .08, .17),
        "lamp": (.22, .22, .36),
        "folder": (.30, .23, .035),
        "pen": (.16, .025, .025),
        "controller": (.20, .12, .055),
        "headphone": (.20, .13, .20),
        "figurine": (.12, .12, .24),
        "plate": (.24, .24, .035),
        "glass": (.09, .09, .16),
        "napkin": (.15, .15, .015),
        "sign": (.35, .15, .65),
        "bin": (.32, .32, .48),
        "planter": (.35, .35, .48),
        "flower": (.14, .14, .26)
    }

    @classmethod
    def dimensions(cls, prop):

        if prop not in cls.PROFILES:
            raise ValueError(
                f"Unsupported decorative prop: {prop}"
            )

        return cls.PROFILES[prop]

    @classmethod
    def build(cls, prop, position, group, category="decorative"):

        w, d, h = cls.dimensions(prop)

        if len(position) != 3 or not all(
            math.isfinite(v) for v in position
        ):
            raise ValueError("Invalid prop position")

        x, y, z = position

        g = EnvironmentGeometryEngine()

        g.begin_group(group, category)

        primary = g.material(
            "PropPrimary", (.18, .42, .72)
        )

        secondary = g.material(
            "PropSecondary", (.85, .83, .72)
        )

        dark = g.material(
            "PropDark", (.07, .09, .12)
        )

        green = g.material(
            "PropLeaf", (.18, .55, .22)
        )

        accent = g.material(
            "PropAccent", (.85, .25, .15)
        )

        name = "Decorative_" + prop

        if prop in (
            "book", "notebook", "magazine", "folder"
        ):

            g.box(
                name + "_Pages",
                (x, y, z + h * .5),
                (w * .95, d * .95, h * .7),
                secondary, bevel=.004
            )

            for level in (.075, .925):

                g.box(
                    name + "_Cover",
                    (x, y, z + h * level),
                    (w, d, h * .15),
                    primary, bevel=.003
                )

        elif prop in ("pen", "pencil"):

            g.cylinder(
                name,
                (x, y, z + h / 2),
                h / 2,
                w,
                primary,
                rotation=(0, math.pi / 2, 0),
                bevel=.002
            )

        elif prop in ("cup", "glass", "vase", "bin"):

            radius = min(w, d) / 2

            g.cylinder(
                name + "_Base",
                (x, y, z + h * .08),
                radius,
                h * .16,
                primary
            )

            g.cylinder(
                name + "_Body",
                (x, y, z + h * .55),
                radius * .94,
                h * .90,
                primary
            )

            g.cylinder(
                name + "_Rim",
                (x, y, z + h * .96),
                radius,
                h * .08,
                secondary
            )

        elif prop in ("plant", "planter", "flower"):

            radius = min(w, d) / 2

            g.cylinder(
                name + "_Pot",
                (x, y, z + h * .20),
                radius * .80,
                h * .40,
                accent
            )

            g.cylinder(
                name + "_Stem",
                (x, y, z + h * .60),
                radius * .08,
                h * .40,
                green
            )

            for i in range(5):

                angle = i * math.tau / 5

                g.sphere(
                    name + "_Leaf",
                    (
                        x + math.cos(angle) * radius * .45,
                        y + math.sin(angle) * radius * .45,
                        z + h * .76
                    ),
                    (
                        radius * .45,
                        radius * .45,
                        h * .14
                    ),
                    green
                )

            if prop == "flower":

                g.sphere(
                    name + "_Bloom",
                    (x, y, z + h * .90),
                    (radius * .45, radius * .45, h * .10),
                    accent
                )

        elif prop == "plate":

            g.cylinder(
                name,
                (x, y, z + h / 2),
                min(w, d) / 2,
                h,
                secondary,
                bevel=.008
            )

        elif prop == "lamp":

            g.cylinder(
                name + "_Base",
                (x, y, z + h * .05),
                w * .45,
                h * .10,
                dark
            )

            g.cylinder(
                name + "_Stand",
                (x, y, z + h * .40),
                w * .07,
                h * .65,
                dark
            )

            g.cylinder(
                name + "_Shade",
                (x, y, z + h * .80),
                w * .50,
                h * .40,
                secondary
            )

        elif prop == "sign":

            g.box(
                name + "_Base",
                (x, y, z + h * .05),
                (w * .65, d, h * .10),
                dark
            )

            g.box(
                name + "_Post",
                (x, y, z + h * .40),
                (w * .10, d * .30, h * .70),
                dark
            )

            g.box(
                name + "_Board",
                (x, y, z + h * .80),
                (w, d * .40, h * .40),
                primary
            )

        elif prop == "figurine":

            g.sphere(
                name + "_Body",
                (x, y, z + h * .35),
                (w * .40, d * .40, h * .35),
                primary
            )

            g.sphere(
                name + "_Head",
                (x, y, z + h * .80),
                (w * .42, d * .42, h * .20),
                secondary
            )

        elif prop == "controller":

            g.box(
                name + "_Body",
                (x, y, z + h * .40),
                (w, d, h * .80),
                dark, bevel=.02
            )

            for side in (-1, 1):

                g.cylinder(
                    name + "_Button",
                    (
                        x + side * w * .30,
                        y,
                        z + h * .90
                    ),
                    d * .13,
                    h * .20,
                    accent
                )

        elif prop == "headphone":

            for side in (-1, 1):

                g.box(
                    name + "_Ear",
                    (
                        x + side * w * .36,
                        y,
                        z + h * .25
                    ),
                    (w * .28, d, h * .50),
                    dark
                )

                g.box(
                    name + "_Side",
                    (
                        x + side * w * .36,
                        y,
                        z + h * .65
                    ),
                    (w * .12, d * .35, h * .60),
                    primary
                )

            g.box(
                name + "_Band",
                (x, y, z + h * .95),
                (w * .84, d * .35, h * .10),
                primary
            )

        else:

            g.box(
                name,
                (x, y, z + h / 2),
                (w, d, h),
                primary,
                bevel=min(w, d, h) * .10
            )

        g.end_group()

        return list(g.objects)
