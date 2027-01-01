import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)


class DetailedResidentialEngine:

    @staticmethod
    def foundation(g, wall_color):

        wall = g.material("Wall", wall_color)
        floor = g.material("Floor", (.48, .32, .20))
        cream = g.material("Cream", (.94, .89, .79))
        wood = g.material("Wood", (.38, .22, .12))

        g.box("Floor", (0, 1, -.13),
              (100, 100, .24), floor, 0)

        g.box("BackWall", (0, 4.5, 6),
              (30, .22, 12), wall)

        g.box("Baseboard", (0, 4.32, .15),
              (30, .12, .30), cream)

        g.box("WallTrim", (0, 4.32, 5.5),
              (30, .12, .12), cream)

        for i in range(-10, 11):

            g.box("FloorSeam", (i * .65, 1, -.006),
                  (.012, 15, .008), wood, 0)

        return cream, wood

    @staticmethod
    def window(g, x, cream):

        glass = g.material("WindowGlass", (.48, .75, .92))
        curtain = g.material("Curtain", (.12, .48, .56))

        g.box("WindowFrame", (x, 4.30, 3.5),
              (2.6, .18, 2.7), cream)

        g.box("WindowGlass", (x, 4.17, 3.5),
              (2.35, .06, 2.45), glass)

        g.box("WindowDivider", (x, 4.11, 3.5),
              (.08, .08, 2.45), cream)

        g.box("WindowCrossbar", (x, 4.11, 3.5),
              (2.35, .08, .08), cream)

        g.box("WindowSill", (x, 4.02, 2.17),
              (2.8, .38, .14), cream)

        g.cylinder("CurtainRod", (x, 4.0, 4.95),
                   .045, 3.1, cream,
                   rotation=(0, math.pi / 2, 0))

        for side in (-1, 1):

            for i in range(5):

                g.box(
                    "CurtainFold",
                    (x + side * (1.02 + i * .11),
                     3.98 - (i % 2) * .06, 3.5),
                    (.16, .15, 2.7),
                    curtain, .07
                )

    @staticmethod
    def plant(g, x, y):

        pot = g.material("PlantPot", (.65, .27, .14))
        soil = g.material("Soil", (.12, .07, .035))
        leaf = g.material("Leaf", (.12, .48, .19))

        g.cylinder("PlantPot", (x, y, .32),
                   .32, .64, pot)

        g.cylinder("PlantSoil", (x, y, .65),
                   .28, .04, soil)

        for i in range(7):

            angle = i * 2 * math.pi / 7

            dx = math.cos(angle) * .24
            dy = math.sin(angle) * .24

            obj = g.sphere(
                "PlantLeaf",
                (x + dx, y + dy, 1.02 + (i % 3) * .15),
                (.18, .12, .40),
                leaf
            )

            obj.rotation_euler = (
                -.45 * math.sin(angle),
                .45 * math.cos(angle),
                angle
            )

    @staticmethod
    def lamp(g, x, y):

        metal = g.material("LampMetal", (.28, .30, .32))
        shade = g.material("LampShade", (.96, .79, .46))

        g.cylinder("LampBase", (x, y, .07),
                   .32, .14, metal)

        g.cylinder("LampStand", (x, y, 1.25),
                   .045, 2.4, metal)

        g.cylinder("LampShade", (x, y, 2.50),
                   .38, .48, shade, bevel=.04)

    @staticmethod
    def living_room():

        g = EnvironmentGeometryEngine()

        cream, wood = DetailedResidentialEngine.foundation(
            g, (.76, .82, .86)
        )

        fabric = g.material("SofaFabric", (.22, .42, .58))
        cushion = g.material("Cushion", (.92, .57, .20))
        rug = g.material("Rug", (.36, .49, .57))
        black = g.material("TVBlack", (.025, .03, .04))
        screen = g.material("TVScreen", (.09, .16, .22))

        # Sofa

        g.begin_group("living_room_sofa", category="furniture")

        g.box("SofaBase", (-1.8, 3.0, .45),
              (3.8, 1.3, .55), fabric, .18)

        g.box("SofaBack", (-1.8, 3.55, 1.1),
              (3.8, .38, 1.1), fabric, .16)

        for x in (-3.55, -.05):

            g.box("SofaArm", (x, 3.0, .85),
                  (.38, 1.3, .65), fabric, .15)

        for x in (-2.85, -1.8, -.75):

            g.box("SeatCushion", (x, 2.85, .82),
                  (1.0, .85, .25), fabric, .10)

            g.box("BackCushion", (x, 3.30, 1.22),
                  (.95, .22, .75), fabric, .10)

        for x in (-3.0, -.65):

            g.box("ThrowPillow", (x, 3.02, 1.25),
                  (.48, .22, .48), cushion, .10,
                  rotation=(0, .18, 0))

        g.end_group()

        # Background coffee table and rug

        g.box("Rug", (-1.8, 2.35, .005),
              (4.2, 2.5, .025), rug, .01)

        g.begin_group("living_room_coffee_table", category="furniture")

        g.box("CoffeeTable", (-1.8, 1.85, .62),
              (1.7, .75, .13), wood, .07)

        for x in (-2.45, -1.15):

            for y in (1.60, 2.10):

                g.cylinder("TableLeg", (x, y, .28),
                           .055, .56, wood)

        g.box("Magazine", (-2.1, 1.85, .71),
              (.45, .32, .05), cream)

        g.cylinder("Cup", (-1.35, 1.85, .78),
                   .09, .18, cushion)

        g.end_group()

        # Television and cabinet

        g.begin_group("living_room_television", category="furniture")

        g.box("TVCabinet", (3.1, 3.55, .55),
              (2.8, .75, 1.0), wood, .07)

        for x in (2.45, 3.75):

            g.box("CabinetDoor", (x, 3.14, .55),
                  (1.2, .08, .78), cream)

            g.sphere("CabinetHandle", (x, 3.08, .55),
                     (.06, .035, .06), black)

        g.box("TVFrame", (3.1, 3.7, 2.05),
              (2.8, .20, 1.65), black)

        g.box("TVScreen", (3.1, 3.58, 2.05),
              (2.6, .045, 1.45), screen)

        g.box("TVStand", (3.1, 3.7, 1.15),
              (.7, .45, .15), black)

        g.end_group()

        DetailedResidentialEngine.window(g, -4.9, cream)
        g.begin_group("living_room_plant", category="decorative")

        DetailedResidentialEngine.plant(g, 5.3, 3.5)

        g.end_group()

        g.begin_group("living_room_lamp", category="decorative")

        DetailedResidentialEngine.lamp(g, -4.5, 3.4)

        g.end_group()

        # Wall art

        for x in (-2.8, -1.1):

            g.box("PictureFrame", (x, 4.30, 3.6),
                  (1.3, .15, 1.5), wood)

            g.box("PictureCanvas", (x, 4.20, 3.6),
                  (1.15, .04, 1.35), cream)

            g.sphere("PictureArt", (x, 4.16, 3.7),
                     (.38, .025, .38), cushion)

        return g.summary()

    @staticmethod
    def bedroom():

        g = EnvironmentGeometryEngine()

        cream, wood = DetailedResidentialEngine.foundation(
            g, (.56, .72, .86)
        )

        blanket = g.material("Blanket", (.10, .30, .76))
        pillow = g.material("Pillow", (.96, .95, .89))
        accent = g.material("Accent", (.90, .38, .12))
        metal = g.material("Handle", (.35, .36, .38))

        # Bed and bedding

        g.begin_group("bedroom_bed", category="furniture")

        g.box("BedFrame", (-2.0, 3.0, .40),
              (2.9, 2.4, .45), wood, .10)

        g.box("Headboard", (-2.0, 4.05, 1.20),
              (3.0, .22, 1.8), wood, .12)

        g.box("Mattress", (-2.0, 3.0, .77),
              (2.75, 2.25, .32), pillow, .13)

        g.box("Blanket", (-2.0, 2.70, .98),
              (2.78, 1.55, .16), blanket, .10)

        g.box("BlanketFold", (-2.0, 3.42, 1.06),
              (2.75, .30, .14), accent, .06)

        for x in (-2.65, -1.35):

            g.box("Pillow", (x, 3.70, 1.05),
                  (1.05, .55, .25), pillow, .12)

        g.end_group()

        # Bedside cabinet

        g.begin_group("bedroom_nightstand", category="furniture")

        g.box("Nightstand", (.15, 3.65, .55),
              (.85, .75, 1.0), wood)

        for z in (.32, .76):

            g.box("Drawer", (.15, 3.23, z),
                  (.72, .09, .36), cream)

            g.sphere("DrawerHandle", (.15, 3.17, z),
                     (.08, .04, .04), metal)

        g.cylinder("BedsideLampBase", (.15, 3.65, 1.10),
                   .18, .10, metal)

        g.cylinder("BedsideLampStem", (.15, 3.65, 1.36),
                   .035, .45, metal)

        g.cylinder("BedsideLampShade", (.15, 3.65, 1.66),
                   .24, .38, accent, bevel=.04)

        g.end_group()

        # Wardrobe

        g.begin_group("bedroom_wardrobe", category="furniture")

        g.box("Wardrobe", (3.2, 3.65, 1.65),
              (2.6, 1.0, 3.3), wood, .08)

        for x in (2.57, 3.83):

            g.box("WardrobeDoor", (x, 3.10, 1.65),
                  (1.20, .12, 3.12), cream)

        for x in (3.0, 3.4):

            g.cylinder("WardrobeHandle", (x, 3.0, 1.6),
                       .035, .38, metal)

        g.end_group()

        # Wall shelf and books

        g.box("WallShelf", (3.2, 4.02, 4.0),
              (2.5, .48, .12), wood)

        for i in range(8):

            color = (blanket, accent, cream)[i % 3]

            g.box(
                "ShelfBook",
                (2.35 + i * .22, 4.0, 4.30),
                (.18, .30, .46),
                color, .015
            )

        g.box("BedroomRug", (-1.0, 1.6, .005),
              (3.5, 1.5, .025), accent, .01)

        DetailedResidentialEngine.window(g, -5.0, cream)
        g.begin_group("bedroom_plant", category="decorative")

        DetailedResidentialEngine.plant(g, 5.2, 3.5)

        g.end_group()

        g.box("WallPictureFrame", (-2.0, 4.30, 3.6),
              (2.0, .15, 1.2), wood)

        g.box("WallPicture", (-2.0, 4.20, 3.6),
              (1.8, .04, 1.0), cream)

        g.text("WallMessage", "DREAM BIG",
               (-2.0, 4.16, 3.6), blanket, .23)

        return g.summary()
