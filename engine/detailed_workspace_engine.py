import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)

from detailed_residential_engine import (
    DetailedResidentialEngine
)


class DetailedWorkspaceEngine:

    @staticmethod
    def workstation(g, x, y, gaming=False):

        g.begin_group(
            f"workstation_{x:g}_{y:g}",
            category="furniture"
        )

        wood = g.material("DeskSurface", (.35, .23, .15))
        metal = g.material("DeskMetal", (.18, .21, .25))
        black = g.material("ComputerBlack", (.025, .03, .04))
        screen = g.material("MonitorScreen", (.08, .18, .30))
        keys = g.material("KeyboardKeys", (.30, .34, .39))
        accent = g.material(
            "WorkspaceAccent",
            (.18, .65, .95) if gaming else (.22, .38, .55)
        )

        # Desk and supporting structure

        g.box("DeskTop", (x, y, 1.05),
              (2.2, 1.0, .16), wood, .06)

        for dx in (-.9, .9):

            for dy in (-.35, .35):

                g.box("DeskLeg",
                      (x + dx, y + dy, .48),
                      (.12, .12, .96), metal)

        g.box("DeskSupport", (x, y + .35, .65),
              (1.85, .10, .14), metal)

        # Computer monitor

        g.box("MonitorFrame", (x, y + .25, 1.85),
              (1.35, .15, .85), black, .05)

        g.box("MonitorScreen", (x, y + .16, 1.85),
              (1.23, .035, .73), screen, .02)

        g.box("MonitorStand", (x, y + .25, 1.30),
              (.13, .13, .38), metal)

        g.box("MonitorBase", (x, y + .20, 1.16),
              (.48, .30, .06), black)

        # Screen interface details

        for i in range(4):

            g.box("ScreenContent",
                  (x - .15, y + .137, 2.08 - i * .13),
                  (.65 - i * .07, .008, .035),
                  accent, .002)

        # Keyboard

        g.box("Keyboard", (x, y - .25, 1.17),
              (.85, .30, .07), black, .03)

        for row in range(3):

            for col in range(10):

                g.box(
                    "KeyboardKey",
                    (x - .36 + col * .08,
                     y - .34 + row * .085, 1.215),
                    (.06, .065, .025),
                    accent if gaming else keys,
                    .008
                )

        # Mouse and mousepad

        g.box("Mousepad", (x + .75, y - .22, 1.14),
              (.40, .40, .02), black)

        g.sphere("Mouse", (x + .75, y - .22, 1.20),
                 (.10, .15, .06), keys)

        # Computer tower

        g.box("ComputerTower", (x + .78, y + .20, 1.55),
              (.35, .55, .82), black)

        g.box("TowerFront", (x + .78, y - .09, 1.55),
              (.29, .035, .73), metal)

        for z in (1.35, 1.65):

            g.cylinder(
                "TowerFan",
                (x + .78, y - .12, z),
                .11, .035,
                accent if gaming else black,
                rotation=(math.pi / 2, 0, 0)
            )

        # Chair

        chair_y = y + .90

        g.box("ChairSeat", (x, chair_y, .65),
              (.80, .75, .18), accent, .08)

        g.box("ChairBack", (x, chair_y + .30, 1.20),
              (.78, .18, 1.0 if gaming else .75),
              accent, .08)

        g.cylinder("ChairStem", (x, chair_y, .32),
                   .08, .55, metal)

        for i in range(5):

            angle = i * math.pi * 2 / 5

            dx = math.cos(angle) * .28
            dy = math.sin(angle) * .28

            g.box(
                "ChairBase",
                (x + dx / 2, chair_y + dy / 2, .13),
                (.32, .07, .07), metal,
                rotation=(0, 0, angle)
            )

            g.sphere("ChairWheel",
                     (x + dx, chair_y + dy, .08),
                     (.075, .055, .075), black)

        if gaming:

            for dx in (-.45, .45):

                g.box("ChairArmrest",
                      (x + dx, chair_y, .95),
                      (.12, .45, .12), black)

            g.box("ChairHeadrest",
                  (x, chair_y + .27, 1.75),
                  (.48, .20, .25), black, .08)

        g.end_group()

    @staticmethod
    def office():

        g = EnvironmentGeometryEngine()

        cream, wood = DetailedResidentialEngine.foundation(
            g, (.76, .80, .83)
        )

        blue = g.material("OfficeBlue", (.15, .34, .58))
        paper = g.material("Paper", (.96, .95, .89))
        black = g.material("Black", (.035, .04, .05))
        green = g.material("FolderGreen", (.22, .55, .35))
        red = g.material("FolderRed", (.68, .18, .15))

        # Two office workstations

        for x in (-2.8, 2.8):

            DetailedWorkspaceEngine.workstation(
                g, x, 2.65
            )

        # Filing cabinet

        g.box("FilingCabinet", (0, 3.65, 1.25),
              (1.5, .85, 2.5), wood)

        for z in (.40, 1.20, 2.0):

            g.box("CabinetDrawer", (0, 3.19, z),
                  (1.35, .10, .65), cream)

            g.box("DrawerHandle", (0, 3.10, z),
                  (.30, .10, .06), black)

        # Wall shelf and document folders

        g.box("OfficeShelf", (0, 4.02, 3.05),
              (2.2, .48, .12), wood)

        for i in range(8):

            g.box(
                "DocumentFolder",
                (-.82 + i * .23, 4.0, 3.40),
                (.18, .32, .58),
                (blue, green, red)[i % 3]
            )

        # Noticeboard

        g.box("NoticeboardFrame", (0, 4.30, 4.45),
              (3.1, .16, 1.25), wood)

        g.box("Noticeboard", (0, 4.19, 4.45),
              (2.9, .05, 1.05), cream)

        for x in (-.85, 0, .85):

            g.box("PinnedDocument", (x, 4.15, 4.45),
                  (.58, .025, .70), paper)

            for i in range(4):

                g.box("DocumentLine",
                      (x, 4.13, 4.62 - i * .10),
                      (.38, .008, .025), blue, 0)

        g.text("OfficeTitle", "TEAM WORK",
               (0, 4.20, 5.30), blue, .28)

        DetailedResidentialEngine.window(g, -5.2, cream)
        DetailedResidentialEngine.plant(g, 5.2, 3.5)

        return g.summary()

    @staticmethod
    def gaming_room():

        g = EnvironmentGeometryEngine()

        cream, wood = DetailedResidentialEngine.foundation(
            g, (.11, .14, .23)
        )

        cyan = g.material("RGBBlue", (.05, .65, 1.0))
        purple = g.material("RGBPurple", (.58, .12, .95))
        pink = g.material("RGBPink", (.95, .12, .48))
        black = g.material("GamingBlack", (.025, .03, .05))
        panel = g.material("AcousticPanel", (.18, .20, .30))

        # Gaming workstations

        for x in (-2.7, 2.7):

            DetailedWorkspaceEngine.workstation(
                g, x, 2.65, gaming=True
            )

        # Decorative RGB strips

        for x in (-5.0, 5.0):

            g.box("VerticalRGB", (x, 4.27, 2.8),
                  (.09, .10, 5.0), cyan)

        g.box("HorizontalRGB", (0, 4.27, 5.3),
              (10.0, .10, .09), purple)

        # Acoustic wall panels

        for row in range(3):

            for col in range(7):

                x = -2.7 + col * .9
                z = 2.9 + row * .65

                g.box(
                    "AcousticPanel",
                    (x, 4.28, z),
                    (.80, .18, .55),
                    (panel, black)[(row + col) % 2],
                    .06
                )

        # Gaming logo

        g.box("GamingSign", (0, 4.10, 4.25),
              (3.2, .18, .75), black)

        g.text("GamingTitle", "GAME ZONE",
               (0, 3.99, 4.25), cyan, .35)

        # Decorative controller shelf

        g.box("GamingShelf", (0, 3.95, 2.3),
              (2.1, .60, .14), wood)

        for x in (-.55, .55):

            g.box("GameController", (x, 3.9, 2.53),
                  (.75, .30, .30), black, .12)

            for dx in (-.22, .22):

                g.sphere(
                    "ControllerStick",
                    (x + dx, 3.72, 2.53),
                    (.075, .055, .075), purple
                )

            for i in range(4):

                angle = i * math.pi / 2

                g.sphere(
                    "ControllerButton",
                    (x + .10 * math.cos(angle),
                     3.72,
                     2.53 + .10 * math.sin(angle)),
                    (.035, .025, .035),
                    (cyan, pink)[i % 2]
                )

        return g.summary()
