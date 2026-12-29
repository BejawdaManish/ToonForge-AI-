import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)


class DetailedOutdoorEngine:

    @staticmethod
    def tree(g, x, y, height=3.5):

        g.begin_group(
            f"outdoor_tree_{x:g}_{y:g}",
            category="decorative"
        )

        bark = g.material("TreeBark", (.30, .17, .08))
        leaf = g.material("TreeLeaf", (.16, .48, .19))
        light_leaf = g.material("LightLeaf", (.32, .65, .22))

        g.cylinder(
            "TreeTrunk", (x, y, height * .32),
            .16, height * .64, bark
        )

        for i in range(6):

            angle = i * math.pi / 3

            g.sphere(
                "TreeCanopy",
                (x + .48 * math.cos(angle),
                 y + .48 * math.sin(angle),
                 height * .78),
                (.65, .65, .78),
                leaf if i % 2 == 0 else light_leaf
            )

        g.sphere(
            "TreeTop", (x, y, height),
            (.72, .72, .65), light_leaf
        )

        g.end_group()

    @staticmethod
    def bench(g, x, y):

        g.begin_group(
            f"park_bench_{x:g}_{y:g}",
            category="furniture"
        )

        wood = g.material("BenchWood", (.52, .29, .12))
        metal = g.material("BenchMetal", (.18, .22, .24))

        for i in range(4):

            g.box(
                "BenchSeat",
                (x, y - .24 + i * .16, .65),
                (1.8, .14, .12), wood
            )

        for i in range(3):

            g.box(
                "BenchBack",
                (x, y + .30, .88 + i * .17),
                (1.8, .12, .14), wood
            )

        for dx in (-.72, .72):

            for dy in (-.22, .22):

                g.box(
                    "BenchLeg",
                    (x + dx, y + dy, .30),
                    (.10, .10, .60), metal
                )

            g.box(
                "BenchBackSupport",
                (x + dx, y + .34, .90),
                (.10, .10, .85), metal
            )

            g.box(
                "BenchArmrest",
                (x + dx, y, .88),
                (.12, .65, .10), metal
            )

        g.end_group()

    @staticmethod
    def streetlamp(g, x, y):

        g.begin_group(
            f"outdoor_lamp_{x:g}_{y:g}",
            category="decorative"
        )

        metal = g.material("LampMetal", (.17, .20, .24))
        bulb = g.material("LampBulb", (.98, .87, .56))

        g.cylinder("LampBase", (x, y, .12),
                   .25, .24, metal)

        g.cylinder("LampPole", (x, y, 2.80),
                   .085, 5.4, metal)

        g.box("LampArm", (x, y - .30, 5.50),
              (.12, .70, .12), metal)

        g.box("LampHousing", (x, y - .60, 5.42),
              (.35, .48, .18), metal)

        g.box("LampGlass", (x, y - .60, 5.30),
              (.28, .36, .08), bulb)

        g.end_group()

    @staticmethod
    def building(g, x, width, height, color, label):

        facade = g.material("Building_" + label, color)
        cream = g.material("WindowFrame", (.92, .88, .78))
        glass = g.material("BuildingGlass", (.30, .58, .75))
        dark = g.material("BuildingDoor", (.16, .20, .25))
        roof = g.material("Roof", (.25, .28, .32))

        g.box(
            "Building", (x, 7.0, height / 2),
            (width, 3.0, height), facade, .08
        )

        g.box(
            "RoofTrim", (x, 7.0, height + .10),
            (width + .20, 3.2, .22), roof
        )

        # Windows on upper floors

        for row in range(int((height - 4.5) / 2.2)):

            for col in (-1, 0, 1):

                wx = x + col * width / 3.8
                z = 5.0 + row * 2.2

                g.box("WindowFrame", (wx, 5.43, z),
                      (1.10, .14, 1.45), cream)

                g.box("WindowGlass", (wx, 5.34, z),
                      (.95, .05, 1.30), glass)

                g.box("WindowDivider", (wx, 5.30, z),
                      (.055, .04, 1.30), cream)

        # Entrance and shop sign

        g.box("ShopDoor", (x, 5.40, 1.90),
              (1.65, .15, 3.80), dark)

        g.box("DoorGlass", (x, 5.30, 2.20),
              (1.35, .05, 2.60), glass)

        g.box("ShopSign", (x, 5.30, 4.20),
              (width - .40, .18, .45), dark)

        g.text("ShopName", label,
               (x, 5.18, 4.20), cream, .25)

    @staticmethod
    def street():

        g = EnvironmentGeometryEngine()

        asphalt = g.material("Asphalt", (.19, .21, .24))
        pavement = g.material("Pavement", (.65, .65, .61))
        white = g.material("RoadWhite", (.95, .95, .90))
        yellow = g.material("RoadYellow", (.95, .68, .12))

        # Ground and sidewalk

        g.box("StreetGround", (0, 0, -.13),
              (100, 100, .24), asphalt, 0)

        g.box("Sidewalk", (0, 3.7, -.04),
              (30, 3.0, .08), pavement, .02)

        g.box("Curb", (0, 2.18, .035),
              (30, .15, .15), white)

        for i in range(-12, 13):

            g.box("PavementSeam", (i * .80, 3.7, .003),
                  (.012, 3.0, .008), asphalt, 0)

        for i in range(-8, 9):

            g.box("RoadMarking", (i * 1.5, -2.5, -.005),
                  (.80, .10, .012), yellow, 0)

        # Background buildings

        for x, height, color, label in (
            (-6.0, 14.0, (.85, .38, .20), "CAFE"),
            (0, 17.0, (.22, .52, .78), "CITY MART"),
            (6.0, 12.0, (.85, .65, .22), "BOOK SHOP")
        ):

            DetailedOutdoorEngine.building(
                g, x, 5.5, height, color, label
            )

        for x in (-4.5, 4.5):

            DetailedOutdoorEngine.streetlamp(g, x, 3.2)

        DetailedOutdoorEngine.tree(g, -3.2, 4.6, 6.5)
        DetailedOutdoorEngine.tree(g, 3.2, 4.6, 6.0)

        return g.summary()

    @staticmethod
    def park():

        g = EnvironmentGeometryEngine()

        grass = g.material("Grass", (.26, .57, .19))
        path = g.material("Path", (.76, .66, .49))
        stone = g.material("PathStone", (.58, .58, .53))
        green = g.material("BushGreen", (.12, .42, .17))
        flower_red = g.material("FlowerRed", (.86, .15, .23))
        flower_yellow = g.material("FlowerYellow", (.96, .73, .10))
        fence = g.material("FenceWood", (.65, .43, .23))

        # Ground and walking path

        g.box("ParkGround", (0, 0, -.13),
              (100, 100, .24), grass, 0)

        g.box("WalkingPath", (0, 0, -.005),
              (30, 2.8, .015), path, 0)

        for x in range(-12, 13):

            for y in (-1.45, 1.45):

                g.box(
                    "PathBorder",
                    (x * .75, y, .045),
                    (.70, .18, .10), stone
                )

        # Trees and benches

        for x, y, height in (
            (-6.0, 4.5, 4.2),
            (-3.0, 5.0, 3.8),
            (0, 5.8, 4.5),
            (3.0, 5.0, 3.7),
            (6.0, 4.5, 4.1)
        ):

            DetailedOutdoorEngine.tree(
                g, x, y, height
            )

        for x in (-2.8, 2.8):

            DetailedOutdoorEngine.bench(g, x, 2.7)

        for x in (-5.0, 5.0):

            DetailedOutdoorEngine.streetlamp(g, x, 3.2)

        # Bushes and flower beds

        for x in (-6.0, -4.5, 4.5, 6.0):

            for i in range(3):

                g.sphere(
                    "Bush",
                    (x + (i - 1) * .30, 3.8, .45),
                    (.40, .40, .48), green
                )

            for i in range(5):

                fx = x - .40 + i * .20

                g.cylinder(
                    "FlowerStem", (fx, 3.25, .20),
                    .018, .40, green
                )

                g.sphere(
                    "FlowerHead", (fx, 3.25, .43),
                    (.09, .09, .07),
                    flower_red if i % 2 else flower_yellow
                )

        # Decorative rear fence

        for i in range(-10, 11):

            g.box("FencePost", (i * .75, 7.0, .60),
                  (.12, .12, 1.20), fence)

        for z in (.40, .90):

            g.box("FenceRail", (0, 7.0, z),
                  (15.2, .12, .12), fence)

        # Park sign

        for x in (-.85, .85):

            g.box("SignPost", (x, 4.0, 1.0),
                  (.12, .12, 2.0), fence)

        g.box("ParkSign", (0, 4.0, 2.0),
              (2.3, .18, .65), fence)

        g.text("ParkName", "CITY PARK",
               (0, 3.89, 2.0), flower_yellow, .30)

        return g.summary()
