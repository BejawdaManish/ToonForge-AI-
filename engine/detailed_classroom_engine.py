import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)


class DetailedClassroomEngine:

    @staticmethod
    def build():

        g = EnvironmentGeometryEngine()

        wall = g.material("ClassroomWall", (.44, .72, .66))
        cream = g.material("Cream", (.94, .89, .77))
        wood = g.material("DeskWood", (.62, .34, .13))
        dark_wood = g.material("DarkWood", (.25, .13, .07))
        floor = g.material("Floor", (.72, .54, .35))
        board = g.material("Blackboard", (.025, .19, .12))
        chalk = g.material("Chalk", (.95, .95, .88))
        blue = g.material("ChairBlue", (.08, .30, .82))
        red = g.material("BookRed", (.88, .10, .08))
        yellow = g.material("BookYellow", (.95, .65, .12))
        green = g.material("BookGreen", (.12, .64, .22))
        glass = g.material("WindowGlass", (.48, .75, .92))
        metal = g.material("Metal", (.25, .29, .33), .4, .35)
        black = g.material("Black", (.025, .03, .035))

        # Architectural foundation.

        g.box("Floor", (0, 1, -.13),
              (100, 100, .24), floor, 0)

        g.box("BackWall", (0, 4.5, 6),
              (30, .22, 12), wall)

        g.box("Baseboard", (0, 4.32, .15),
              (30, .12, .30), cream)

        g.box("WallTrim", (0, 4.32, 5.5),
              (30, .12, .12), cream)

        for x in range(-8, 9):

            g.box("FloorSeam", (x * .85, 1, -.006),
                  (.012, 15, .008), dark_wood, 0)

        # Horizontal classroom tile divisions.

        for y in range(-8, 5):

            g.box(
                "FloorCrossSeam",
                (0, y * .85, -.006),
                (14.45, .012, .008),
                dark_wood, 0
            )

        # Side walls for cinematic camera coverage.

        for side in (-1, 1):

            x = side * 8.5

            g.box(
                "SideWall",
                (x, -2.5, 6),
                (.22, 14, 12),
                wall
            )

            g.box(
                "SideBaseboard",
                (x - side * .16, -2.5, .15),
                (.12, 14, .30),
                cream
            )

            g.box(
                "SideWallTrim",
                (x - side * .16, -2.5, 5.5),
                (.12, 14, .12),
                cream
            )

        # Detailed blackboard.

        g.box("BoardFrame", (0, 4.30, 3.40),
              (6.2, .18, 2.65), dark_wood)

        g.box("Blackboard", (0, 4.17, 3.40),
              (5.9, .08, 2.35), board)

        g.box("ChalkTray", (0, 4.04, 2.17),
              (6.0, .32, .12), wood)

        g.text("BoardTitle", "TODAY'S LESSON",
               (0, 4.11, 4.18), chalk, .30)

        g.text("BoardEquation", "2 + 2 = 4",
               (-1.25, 4.11, 3.55), chalk, .32)

        g.text("BoardMessage", "Keep Learning!",
               (1.25, 4.11, 2.85), chalk, .23)

        g.box("BoardUnderline", (0, 4.11, 3.94),
              (3.4, .012, .025), chalk, 0)

        for x in (-1.8, -1.5, -1.2):

            g.cylinder("ChalkStick", (x, 4.0, 2.26),
                       .035, .20, chalk,
                       rotation=(0, math.pi / 2, 0))

        g.box("BoardEraser", (2.0, 4.0, 2.28),
              (.36, .18, .12), dark_wood)

        # Detailed classroom windows.

        for x in (-5.0, 5.0):

            g.box("WindowFrame", (x, 4.30, 3.5),
                  (2.4, .18, 2.6), cream)

            g.box("WindowPane", (x, 4.17, 3.5),
                  (2.15, .06, 2.35), glass)

            g.box("WindowMullion", (x, 4.11, 3.5),
                  (.09, .08, 2.35), cream)

            g.box("WindowCrossbar", (x, 4.11, 3.5),
                  (2.15, .08, .09), cream)

            g.box("WindowSill", (x, 4.04, 2.17),
                  (2.6, .40, .13), cream)

        # Wall clock.

        clock_rotation = (math.pi / 2, 0, 0)

        g.cylinder("ClockFrame", (0, 4.29, 5.0),
                   .38, .14, dark_wood,
                   rotation=clock_rotation)

        g.cylinder("ClockFace", (0, 4.19, 5.0),
                   .33, .06, cream,
                   rotation=clock_rotation)

        for i in range(12):

            angle = i * math.pi / 6

            g.sphere(
                "ClockMarker",
                (.27 * math.sin(angle), 4.145,
                 5.0 + .27 * math.cos(angle)),
                (.022, .012, .022),
                black
            )

        g.box("ClockHourHand", (.07, 4.13, 5.05),
              (.18, .025, .035), black,
              rotation=(0, -.6, 0))

        g.box("ClockMinuteHand", (0, 4.12, 5.12),
              (.025, .025, .24), black)

        # Desks, chairs and study materials.

        for index, x in enumerate((-3.5, 0, 3.5)):

            g.begin_group(
                f"classroom_desk_set_{index + 1}",
                category="furniture"
            )

            g.box("DeskTop", (x, 2.6, 1.10),
                  (1.75, .95, .15), wood, .06)

            g.box("DeskFront", (x, 2.96, .82),
                  (1.55, .12, .40), dark_wood)

            for dx in (-.68, .68):

                for dy in (-.32, .32):

                    g.cylinder(
                        "DeskLeg",
                        (x + dx, 2.6 + dy, .51),
                        .055, 1.02, metal
                    )

            g.box("ChairSeat", (x, 3.45, .65),
                  (.72, .70, .15), blue, .07)

            g.box("ChairBack", (x, 3.77, 1.05),
                  (.72, .14, .70), blue, .07)

            for dx in (-.25, .25):

                for dy in (-.25, .25):

                    g.cylinder(
                        "ChairLeg",
                        (x + dx, 3.45 + dy, .30),
                        .035, .60, metal
                    )

            book_material = (red, yellow, green)[index]

            g.box("BookCover", (x - .35, 2.6, 1.23),
                  (.48, .34, .10), book_material)

            g.box("BookPages", (x - .35, 2.59, 1.23),
                  (.43, .35, .065), cream, .01)

            g.box("Notebook", (x + .32, 2.58, 1.21),
                  (.42, .30, .055), cream, .01)

            g.cylinder("Pencil", (x + .32, 2.38, 1.26),
                       .018, .25, yellow,
                       rotation=(0, math.pi / 2, 0))

            g.end_group()

        # Educational wall posters.

        for x, title, content, color in (
            (-7.0, "SCIENCE", "Explore", blue),
            (7.0, "MATHS", "Think", green)
        ):

            g.box("PosterFrame", (x, 4.31, 3.5),
                  (1.15, .12, 1.65), wood)

            g.box("PosterPaper", (x, 4.23, 3.5),
                  (1.02, .04, 1.50), cream)

            g.text("PosterTitle", title,
                   (x, 4.20, 3.95), color, .17)

            g.text("PosterContent", content,
                   (x, 4.20, 3.20), black, .16)

            g.sphere("PosterDecoration",
                     (x, 4.19, 3.60),
                     (.18, .025, .18), color)

        # Additional illustrated classroom details.

        panel = g.material(
            "ClassroomLowerWall",
            (.38, .58, .56)
        )

        g.box(
            "LowerWallPanel",
            (0, 4.35, 1.05),
            (16.5, .035, 1.85),
            panel
        )

        for x, title, color in (
            (-2.0, "LEARN", blue),
            (0.0, "CREATE", red),
            (2.0, "EXPLORE", green)
        ):

            g.box(
                "UpperPosterFrame",
                (x, 4.31, 6.45),
                (1.45, .12, 1.05),
                wood
            )

            g.box(
                "UpperPosterPaper",
                (x, 4.23, 6.45),
                (1.32, .04, .92),
                cream
            )

            g.text(
                "UpperPosterTitle",
                title,
                (x, 4.19, 6.70),
                color, .18
            )

            g.sphere(
                "UpperPosterSymbol",
                (x, 4.18, 6.30),
                (.20, .025, .20),
                color
            )

        return g.summary()
