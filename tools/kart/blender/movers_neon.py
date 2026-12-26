"""Moving obstacles of the night city: a small robot taxi and a cleaning robot."""
import math

import props_neon as N
from geo import *  # noqa: F403


def robotaxi():
    """Looks along +Z: the face with headlights drives to the racers."""
    yellow, dark = rgb("ffc81f"), rgb("24264a")
    g = rbox((0, 0.85, 0), (1.9, 0.85, 3.0), 0.35, yellow)
    g += rbox((0, 1.55, -0.2), (1.6, 0.75, 1.7), 0.32, rgb("2a3f70"), GLASS)
    g += rbox((0, 1.98, -0.2), (1.5, 0.18, 1.3), 0.08, yellow)
    g += rbox((0, 2.22, -0.2), (0.75, 0.32, 0.45), 0.12, rgb("fff2a0"), GLOW)
    g += rbox((0, 0.9, 0), (1.96, 0.16, 3.06), 0.04, dark)
    for x in (-0.55, 0.55):
        g += ellipsoid((x, 1.0, 1.5), (0.3, 0.3, 0.14), 10, 7, rgb("d8fbff"), GLOW)
        g += ellipsoid((x, 1.0, -1.52), (0.24, 0.16, 0.1), 8, 5, rgb("ff3050"), GLOW)
    g += rbox((0, 0.6, 1.52), (0.9, 0.14, 0.08), 0.03, N.CYAN, GLOW)
    for x in (-0.95, 0.95):
        for z in (-0.95, 0.95):
            g += lathe([(0.12, -0.2), (0.44, -0.16), (0.44, 0.16), (0.12, 0.2)], 12, rgb("2c2f3c"), MATTE, cap0=True, cap1=True).rot(rz=90).move(x, 0.44, z)
            g += torus((0, 0, 0), 0.27, 0.05, 10, 4, N.MAGENTA, GLOW).rot(rz=90).move(x * 1.22, 0.44, z)
    return g


def cleaner():
    """A round street cleaning robot with brushes."""
    g = lathe([(0.95, 0.25), (1.1, 0.45), (1.05, 0.9), (0.8, 1.35), (0.35, 1.6), (0.05, 1.66)], 16, rgb("dfe8ff"), cap0=True)
    g += torus((0, 0.62, 0), 1.1, 0.09, 18, 5, N.CYAN, GLOW)
    g += rbox((0, 1.12, 0.82), (0.9, 0.34, 0.2), 0.08, rgb("1c2040"))
    for x in (-0.22, 0.22):
        g += ellipsoid((x, 1.13, 0.94), (0.12, 0.13, 0.06), 8, 5, rgb("5affc8"), GLOW)
    g += tube([(0, 1.6, 0), (0, 2.05, 0)], 0.05, 5, N.STEEL)
    g += ellipsoid((0, 2.15, 0), (0.2, 0.2, 0.2), 8, 6, rgb("ffa020"), GLOW)
    for x in (-0.75, 0.75):
        g += lathe([(0.55, 0.04), (0.3, 0.3)], 12, rgb("ff5ab0"), cap0=True, cap1=True).move(x, 0, 0.8)
    return g


MOVERS = dict(robotaxi=robotaxi, cleaner=cleaner)
