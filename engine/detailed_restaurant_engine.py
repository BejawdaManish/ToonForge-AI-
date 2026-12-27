import math

from environment_geometry_engine import (
    EnvironmentGeometryEngine
)

from detailed_residential_engine import (
    DetailedResidentialEngine
)


class DetailedRestaurantEngine:

    @staticmethod
    def dining_table(g, x, y):

        g.begin_group(
            f"dining_table_{x:g}_{y:g}",
            category="furniture"
        )

        wood = g.material("TableWood", (.45, .25, .12))
        metal = g.material("TableMetal", (.22, .24, .26))
        fabric = g.material("ChairFabric", (.65, .18, .12))
        white = g.material("Ceramic", (.95, .94, .88))
        glass = g.material("GlassBlue", (.55, .78, .88))
        green = g.material("DecorationGreen", (.18, .52, .24))

        # Round dining table

        g.cylinder("DiningTable", (x, y, 1.05),
                   .78, .15, wood, bevel=.06)

        g.cylinder("TableStand", (x, y, .49),
                   .12, .98, metal)

        g.cylinder("TableBase", (x, y, .07),
                   .48, .14, metal)

        # Chairs

        for side in (-1, 1):

            cx = x + side * 1.05

            g.box("ChairSeat", (cx, y, .58),
                  (.62, .65, .15), fabric, .07)

            g.box("ChairBack",
                  (cx + side * .28, y, 1.02),
                  (.14, .65, .72), fabric, .07)

            for dx in (-.23, .23):

                for dy in (-.23, .23):

                    g.cylinder(
                        "ChairLeg",
                        (cx + dx, y + dy, .25),
                        .035, .50, metal
                    )

            # Tableware

            px = x + side * .38

            g.cylinder("Plate", (px, y, 1.145),
                       .22, .04, white)

            g.cylinder("PlateCenter", (px, y, 1.17),
                       .16, .015, white)

            g.cylinder("DrinkingGlass",
                       (px, y + .33, 1.24),
                       .075, .22, glass)

            g.box("Napkin", (px, y - .32, 1.145),
                  (.22, .17, .025), fabric, .01)

            g.box("Cutlery", (px + .27, y, 1.15),
                  (.035, .25, .025), metal, .01)

        # Table decoration

        g.cylinder("FlowerVase", (x, y, 1.27),
                   .10, .28, white)

        for i in range(5):

            angle = i * 2 * math.pi / 5

            g.sphere(
                "FlowerLeaf",
                (x + .09 * math.cos(angle),
                 y + .09 * math.sin(angle), 1.48),
                (.08, .06, .16), green
            )

        g.end_group()

    @staticmethod
    def build():

        g = EnvironmentGeometryEngine()

        cream, wood = DetailedResidentialEngine.foundation(
            g, (.86, .73, .58)
        )

        red = g.material("RestaurantRed", (.68, .15, .10))
        black = g.material("RestaurantBlack", (.035, .04, .04))
        gold = g.material("RestaurantGold", (.94, .65, .18))
        white = g.material("RestaurantWhite", (.96, .95, .90))
        metal = g.material("KitchenMetal", (.45, .48, .50), .35, .5)
        green = g.material("RestaurantGreen", (.15, .45, .22))

        # Dining area

        for x in (-3.4, 3.4):

            DetailedRestaurantEngine.dining_table(
                g, x, 2.65
            )

        # Service counter

        g.box("CounterBody", (0, 3.85, .72),
              (3.2, .85, 1.44), wood, .06)

        g.box("CounterTop", (0, 3.85, 1.48),
              (3.4, 1.0, .16), cream, .07)

        for x in (-1.0, 0, 1.0):

            g.box("CounterPanel", (x, 3.40, .75),
                  (.85, .08, 1.1), red)

            g.box("CounterTrim", (x, 3.34, .75),
                  (.65, .035, .06), gold)

        # Cash register

        g.box("CashRegister", (.95, 3.65, 1.68),
              (.65, .45, .25), black)

        g.box("RegisterScreen", (.95, 3.78, 1.94),
              (.45, .12, .28), black)

        g.box("RegisterDisplay", (.95, 3.70, 1.94),
              (.36, .025, .20), green)

        # Coffee machine

        g.box("CoffeeMachine", (-.95, 3.90, 1.93),
              (.80, .55, .72), metal)

        g.box("CoffeeMachineFront", (-.95, 3.60, 1.93),
              (.65, .06, .55), black)

        for x in (-1.15, -.75):

            g.cylinder("CoffeeCup", (x, 3.45, 1.65),
                       .085, .17, white)

        # Menu board

        g.box("MenuFrame", (0, 4.30, 3.65),
              (3.7, .18, 2.3), wood)

        g.box("MenuBoard", (0, 4.17, 3.65),
              (3.45, .08, 2.05), black)

        g.text("MenuTitle", "TODAY'S MENU",
               (0, 4.11, 4.38), gold, .29)

        for index, item in enumerate((
            "PIZZA",
            "BURGER",
            "PASTA",
            "COFFEE"
        )):

            g.text("MenuItem", item,
                   (0, 4.11, 3.94 - index * .36),
                   white, .23)

        # Decorative pendant lamps

        for x in (-3.4, 0, 3.4):

            g.cylinder("PendantCable", (x, 3.1, 5.05),
                       .025, 1.25, black)

            g.cylinder("PendantShade", (x, 3.1, 4.35),
                       .34, .32, red, bevel=.06)

            g.sphere("PendantBulb", (x, 3.1, 4.17),
                     (.19, .19, .09), gold)

        # Wall decorations

        for x, label in (
            (-3.8, "FRESH FOOD"),
            (3.8, "GOOD MOOD")
        ):

            g.box("WallSign", (x, 4.30, 3.45),
                  (2.1, .15, .85), red)

            g.text("WallSignText", label,
                   (x, 4.20, 3.45), white, .23)

        DetailedResidentialEngine.plant(g, -5.5, 3.5)
        DetailedResidentialEngine.plant(g, 5.5, 3.5)

        return g.summary()
