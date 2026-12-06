"""Draw the figures of the note topics/topology/gluing-balls-into-spheres.md.

Writes a light and a dark SVG of each figure into topics/topology/figures/. The
note shows the one that matches the reader's colour scheme. Run it after changing
a label or the layout, then commit the SVGs with the script:

    python -m pip install matplotlib
    python tools/figures/gluing_balls.py

Disks and balls are drawn in an oblique view: a disk is an ellipse, a ball is a
circle with its equator as an ellipse. A point (u, v) of a disk, or of a ball's
equatorial plane, is drawn at (u, centre + FLATTEN * v), so v = -1 is the front.
"""

from pathlib import Path

import matplotlib

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OUTPUT_DIR = Path(__file__).resolve().parents[2] / "topics" / "topology" / "figures"

# Text colours of GitHub's light and dark themes, so the figures read like the page around them.
COLOURS = {"light": "#1f2328", "dark": "#e6edf3"}
GREY = "#7f7f7f"
LOOP = "#e07b00"
FILL_1 = "#2f7fd0"   # disk or ball 1
FILL_2 = "#1a9e77"   # disk or ball 2
FILL_ALPHA = 0.16

FONT_SIZE = 13
FLATTEN = 0.3        # how much a horizontal circle is squashed by the oblique view
UPPER, LOWER = 1.0, -1.0   # centre heights of the two disks or balls in the stacked picture


def half_turn_angles(count=100):
    """Angles from N (0) through E (-pi/2) to S (-pi): the front half of a rim or equator."""
    return np.linspace(0.0, -np.pi, count)


def rim_point(angle, height):
    return np.cos(angle), height + FLATTEN * np.sin(angle)


def label(axes, x, y, text, colour, **options):
    options.setdefault("ha", "center")
    options.setdefault("va", "center")
    options.setdefault("fontsize", FONT_SIZE)
    axes.text(x, y, text, color=colour, **options)


def arrow_along(axes, xs, ys, colour, at=0.55, width=2.2):
    """Draws the curve (xs, ys) with an arrowhead part-way along it."""
    axes.plot(xs, ys, color=colour, linewidth=width, solid_capstyle="round")
    i = int(at * (len(xs) - 1))
    axes.annotate("", xy=(xs[i + 1], ys[i + 1]), xytext=(xs[i - 1], ys[i - 1]),
                  arrowprops={"arrowstyle": "-|>", "color": colour, "linewidth": width,
                              "mutation_scale": 16})


def segment(start, end, count=50):
    t = np.linspace(0.0, 1.0, count)
    return start[0] + t * (end[0] - start[0]), start[1] + t * (end[1] - start[1])


def dot(axes, x, y, colour):
    axes.plot([x], [y], "o", color=colour, markersize=5, zorder=5)


def disk_or_ball(axes, height, fill, ball):
    """A disk (an ellipse) or a ball (a circle with its equator) centred at (0, height)."""
    angles = np.linspace(0.0, 2.0 * np.pi, 200)
    if ball:
        axes.fill(np.cos(angles), height + np.sin(angles), color=fill, alpha=FILL_ALPHA, linewidth=0)
        axes.plot(np.cos(angles), height + np.sin(angles), color=GREY, linewidth=1.4)
        back = np.linspace(0.0, np.pi, 100)
        axes.plot(np.cos(back), height + FLATTEN * np.sin(back), color=GREY, linewidth=1.0,
                  linestyle=(0, (3, 3)))
        front = half_turn_angles()
        axes.plot(np.cos(front), height + FLATTEN * np.sin(front), color=GREY, linewidth=1.0)
    else:
        axes.fill(np.cos(angles), height + FLATTEN * np.sin(angles), color=fill, alpha=FILL_ALPHA,
                  linewidth=0)
        axes.plot(np.cos(angles), height + FLATTEN * np.sin(angles), color=GREY, linewidth=1.4)


def new_axes(axes, xlim, ylim):
    axes.set_xlim(*xlim)
    axes.set_ylim(*ylim)
    axes.set_aspect("equal")
    axes.axis("off")


# ---------- figure 1: two disks become a sphere ----------

def draw_dome_and_bowl(colour):
    figure, (left, right) = plt.subplots(1, 2, figsize=(7.2, 3.4),
                                         gridspec_kw={"width_ratios": [1.0, 1.0], "wspace": 0.35})
    new_axes(left, (-1.6, 1.6), (-1.75, 1.75))
    for height, fill, name in ((UPPER, FILL_1, r"$D_1$"), (LOWER, FILL_2, r"$D_2$")):
        disk_or_ball(left, height, fill, ball=False)
        label(left, -1.42, height, name, colour)
    for x in (-1.0, 1.0):
        left.plot([x, x], [UPPER, LOWER], color=GREY, linewidth=1.0, linestyle=(0, (4, 3)))
    label(left, 0.0, 0.0, "rims identified", colour, fontsize=FONT_SIZE - 2)

    new_axes(right, (-1.6, 1.6), (-1.75, 1.75))
    angles = np.linspace(0.0, np.pi, 100)
    # Northern hemisphere: the outline above the equator's front half.
    upper_x = np.concatenate([np.cos(angles), np.cos(half_turn_angles())[::-1][::-1]])
    upper_y = np.concatenate([np.sin(angles), FLATTEN * np.sin(half_turn_angles())])
    right.fill(upper_x, upper_y, color=FILL_1, alpha=FILL_ALPHA, linewidth=0)
    lower_x = np.concatenate([np.cos(-angles), np.cos(half_turn_angles())[::-1]])
    lower_y = np.concatenate([np.sin(-angles), FLATTEN * np.sin(half_turn_angles())[::-1]])
    right.fill(lower_x, lower_y, color=FILL_2, alpha=FILL_ALPHA, linewidth=0)
    full = np.linspace(0.0, 2.0 * np.pi, 200)
    right.plot(np.cos(full), np.sin(full), color=GREY, linewidth=1.4)
    right.plot(np.cos(angles), FLATTEN * np.sin(angles), color=GREY, linewidth=1.0,
               linestyle=(0, (3, 3)))
    right.plot(np.cos(half_turn_angles()), FLATTEN * np.sin(half_turn_angles()), color=LOOP,
               linewidth=2.2)
    dot(right, 0.0, 1.0, colour)
    dot(right, 0.0, -1.0, colour)
    label(right, 0.0, 1.2, r"$O_1$", colour)
    label(right, 0.0, -1.2, r"$O_2$", colour)
    label(right, 0.0, 0.55, r"$D_1$", colour)
    label(right, 0.0, -0.6, r"$D_2$", colour)
    label(right, 1.12, -0.12, "equator:\nthe shared rim", LOOP, ha="left", fontsize=FONT_SIZE - 2)

    figure.text(0.5, 0.52, r"$\Rightarrow$", fontsize=FONT_SIZE + 6, color=colour, ha="center",
                va="center")
    figure.text(0.5, 0.40, "bulge", fontsize=FONT_SIZE - 2, color=colour, ha="center", va="center")
    return figure


# ---------- figure 2: the great circle as an equator, seen from E ----------

def draw_equator_from_e(colour):
    figure, axes = plt.subplots(figsize=(3.8, 3.6))
    new_axes(axes, (-1.55, 1.55), (-1.55, 1.4))
    full = np.linspace(0.0, 2.0 * np.pi, 200)
    axes.fill(np.cos(full), np.sin(full), color=FILL_1, alpha=FILL_ALPHA, linewidth=0)
    axes.plot(np.cos(full), np.sin(full), color=LOOP, linewidth=2.2)
    for radius in (0.7, 0.42, 0.18):
        axes.plot(radius * np.cos(full), radius * np.sin(full), color=LOOP, linewidth=1.2,
                  linestyle=(0, (4, 3)), alpha=0.8)
    for angle in (np.pi / 4, 3 * np.pi / 4, 5 * np.pi / 4, 7 * np.pi / 4):
        axes.annotate("", xy=(0.3 * np.cos(angle), 0.3 * np.sin(angle)),
                      xytext=(0.9 * np.cos(angle), 0.9 * np.sin(angle)),
                      arrowprops={"arrowstyle": "-|>", "color": colour, "linewidth": 1.0,
                                  "mutation_scale": 12})
    for x, y, text, offset in ((0, 1, r"$O_1$", (0, 0.2)), (0, -1, r"$O_2$", (0, -0.2)),
                               (1, 0, r"$N$", (0.2, 0)), (-1, 0, r"$S$", (-0.2, 0))):
        dot(axes, x, y, colour)
        label(axes, x + offset[0], y + offset[1], text, colour)
    dot(axes, 0, 0, colour)
    label(axes, 0.13, -0.09, r"$E$", colour, ha="left")
    label(axes, 0.0, -1.38, r"$S^2$ seen from above $E$", colour, fontsize=FONT_SIZE - 1)
    return figure


# ---------- figures 3 and 4: push the second half onto the rim, then shrink ----------

def pushed(s, t):
    """Point of the diameter at s in [-1, 1] after a fraction t of the slide onto the rim half N-E-S."""
    angle = (s - 1.0) * np.pi / 2.0
    return (1.0 - t) * s + t * np.cos(angle), t * np.sin(angle)


def draw_push_and_shrink(colour, ball):
    """Three panels: the loop, the slide of its part in piece 2, the shrink inside piece 1."""
    figure, panels = plt.subplots(1, 3, figsize=(9.6, 3.9), gridspec_kw={"wspace": 0.08})
    top = 2.05 if ball else 1.75
    bottom = -2.1 if ball else -1.65
    s = np.linspace(-1.0, 1.0, 120)
    rim_x, rim_y = np.cos(half_turn_angles()), FLATTEN * np.sin(half_turn_angles())
    names = ("ball" if ball else "disk")
    for number, axes in enumerate(panels):
        new_axes(axes, (-1.55, 1.55), (bottom, top))
        upper_height = UPPER * (1.1 if ball else 1.0)
        lower_height = LOWER * (1.1 if ball else 1.0)
        disk_or_ball(axes, upper_height, FILL_1, ball)
        disk_or_ball(axes, lower_height, FILL_2, ball)
        for x in (-1.0, 1.0):
            axes.plot([x, x], [upper_height, lower_height], color=GREY, linewidth=0.9,
                      linestyle=(0, (4, 3)))
        label(axes, 0.0, top - 0.05, ("1. the loop", "2. slide in " + names + " 2",
                                      "3. shrink in " + names + " 1")[number], colour)

        # The part in piece 1 is the diameter S -> O1 -> N in every panel.
        if number < 2:
            arrow_along(axes, *segment((-1.0, upper_height), (0.0, upper_height)), LOOP, at=0.6)
            arrow_along(axes, *segment((0.0, upper_height), (1.0, upper_height)), LOOP, at=0.6)
        if number == 0:
            arrow_along(axes, *segment((1.0, lower_height), (0.0, lower_height)), LOOP, at=0.6)
            arrow_along(axes, *segment((0.0, lower_height), (-1.0, lower_height)), LOOP, at=0.6)
        if number == 1:
            for t in (0.0, 0.35, 0.7):
                x, y = pushed(s, t)
                axes.plot(x, lower_height + FLATTEN * y, color=LOOP, linewidth=1.2,
                          linestyle=(0, (4, 3)), alpha=0.85)
            arrow_along(axes, rim_x, lower_height + rim_y, LOOP, at=0.5)
            # The rim half is shared, so the same curve is also in piece 1.
            arrow_along(axes, rim_x, upper_height + rim_y, LOOP, at=0.5)
            for x0 in (-0.5, 0.0, 0.5):
                x1, y1 = pushed(np.array([x0]), 1.0)
                axes.annotate("", xy=(x1[0], lower_height + FLATTEN * y1[0]),
                              xytext=(x0, lower_height),
                              arrowprops={"arrowstyle": "-|>", "color": colour, "linewidth": 0.9,
                                          "mutation_scale": 10})
        if number == 2:
            loop_x = np.concatenate([np.linspace(-1.0, 1.0, 60), rim_x])
            loop_y = np.concatenate([np.zeros(60), rim_y])
            arrow_along(axes, loop_x, upper_height + loop_y, LOOP, at=0.3)
            for scale in (0.62, 0.3):
                axes.plot(scale * loop_x, upper_height + scale * loop_y, color=LOOP, linewidth=1.2,
                          linestyle=(0, (4, 3)), alpha=0.85)

        for height, centre in ((upper_height, r"$O_1$"), (lower_height, r"$O_2$")):
            dot(axes, 0.0, height, colour)
            label(axes, 0.0, height + (0.62 if ball else 0.45), centre, colour)
            for x, name in ((1.0, r"$N$"), (-1.0, r"$S$")):
                dot(axes, x, height, colour)
                label(axes, x + 0.24 * np.sign(x), height + 0.12, name, colour)
        if number == 1:
            dot(axes, 0.0, lower_height - FLATTEN, colour)
            label(axes, 0.0, lower_height - FLATTEN - 0.2, r"$E$", colour)
    return figure


FIGURES = {
    "two-disks-to-sphere": draw_dome_and_bowl,
    "great-circle-from-e": draw_equator_from_e,
    "push-into-one-disk": lambda colour: draw_push_and_shrink(colour, ball=False),
    "push-into-one-ball": lambda colour: draw_push_and_shrink(colour, ball=True),
}


def main():
    plt.rcParams["svg.fonttype"] = "path"
    plt.rcParams["mathtext.fontset"] = "cm"
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        plt.rcParams["svg.hashsalt"] = name
        for theme, colour in COLOURS.items():
            figure = draw(colour)
            path = OUTPUT_DIR / f"{name}-{theme}.svg"
            figure.savefig(path, transparent=True, bbox_inches="tight", metadata={"Date": None})
            plt.close(figure)
            print(path)


if __name__ == "__main__":
    main()
