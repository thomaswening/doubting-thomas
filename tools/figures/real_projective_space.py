"""Draw the figures of the note topics/topology/real-projective-space.md.

Writes a light and a dark SVG of each figure into topics/topology/figures/. The
note shows the one that matches the reader's colour scheme. Run it after changing
a label or the layout, then commit the SVGs with the script:

    python -m pip install matplotlib
    python tools/figures/real_projective_space.py

The sphere S^2 is drawn in an orthographic view from slightly above the equator.
The hemisphere model is the upper hemisphere seen from straight above: a disk,
where a point (x, y, z) with z >= 0 is drawn at (x, y).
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
PATH = "#e07b00"
PAIR = "#2f7fd0"
UPPER_FILL = "#2f7fd0"
LOWER_FILL = "#1a9e77"
FILL_ALPHA = 0.16
FONT_SIZE = 13

ELEVATION = np.arcsin(0.3)   # the viewer looks down on the equator at this angle
VIEW = np.array([0.0, -np.cos(ELEVATION), np.sin(ELEVATION)])   # towards the viewer


def screen(point):
    """Orthographic image of a point of R^3 seen from VIEW: x stays, up is z tilted by the elevation."""
    x, y, z = point
    return x, z * np.cos(ELEVATION) + y * np.sin(ELEVATION)


def visible(point):
    return float(np.dot(point, VIEW)) >= 0.0


def unit(vector):
    vector = np.asarray(vector, dtype=float)
    return vector / np.linalg.norm(vector)


def label(axes, x, y, text, colour, **options):
    options.setdefault("ha", "center")
    options.setdefault("va", "center")
    options.setdefault("fontsize", FONT_SIZE)
    axes.text(x, y, text, color=colour, **options)


def dot(axes, x, y, colour, hollow=False):
    axes.plot([x], [y], "o", markersize=6, zorder=6, markeredgecolor=colour, markeredgewidth=1.4,
              markerfacecolor="none" if hollow else colour)


def new_axes(axes, xlim, ylim):
    axes.set_xlim(*xlim)
    axes.set_ylim(*ylim)
    axes.set_aspect("equal")
    axes.axis("off")


def arrow_head(axes, xs, ys, colour, at=0.5, width=2.2):
    i = max(1, min(len(xs) - 2, int(at * (len(xs) - 1))))
    axes.annotate("", xy=(xs[i + 1], ys[i + 1]), xytext=(xs[i - 1], ys[i - 1]),
                  arrowprops={"arrowstyle": "-|>", "color": colour, "linewidth": width,
                              "mutation_scale": 16})


def curve_on_sphere(axes, points, colour, width=2.2, arrow_at=None):
    """Draws a curve on the sphere, solid where it faces the viewer and dashed behind."""
    xs, ys = zip(*(screen(p) for p in points))
    xs, ys = np.array(xs), np.array(ys)
    front = np.array([visible(p) for p in points])
    for i in range(len(points) - 1):
        style = "-" if front[i] and front[i + 1] else (0, (3, 3))
        axes.plot(xs[i:i + 2], ys[i:i + 2], color=colour, linewidth=width if style == "-" else 1.3,
                  linestyle=style, solid_capstyle="round")
    if arrow_at is not None:
        arrow_head(axes, xs, ys, colour, at=arrow_at, width=width)
    return xs, ys


def sphere(axes):
    """S^2 with its upper and lower hemispheres shaded and the equator drawn."""
    t = np.linspace(0.0, 2.0 * np.pi, 240)
    flat = np.sin(ELEVATION)
    # Upper hemisphere: the outline from the right end of the equator over the top to the left
    # end, then back along the front half of the equator.
    over = np.linspace(0.0, np.pi, 120)
    front = np.linspace(np.pi, 2.0 * np.pi, 120)
    axes.fill(np.concatenate([np.cos(over), np.cos(front)]),
              np.concatenate([np.sin(over), flat * np.sin(front)]),
              color=UPPER_FILL, alpha=FILL_ALPHA, linewidth=0)
    axes.fill(np.concatenate([np.cos(front), np.cos(over)]),
              np.concatenate([-np.sin(front - np.pi), flat * np.sin(over + np.pi)]),
              color=LOWER_FILL, alpha=FILL_ALPHA, linewidth=0)
    axes.plot(np.cos(t), np.sin(t), color=GREY, linewidth=1.4)
    axes.plot(np.cos(over), flat * np.sin(over), color=GREY, linewidth=1.0, linestyle=(0, (3, 3)))
    axes.plot(np.cos(front), flat * np.sin(front), color=GREY, linewidth=1.0)


def disk(axes):
    """The hemisphere model of RP^2: the upper hemisphere seen from above."""
    t = np.linspace(0.0, 2.0 * np.pi, 240)
    axes.fill(np.cos(t), np.sin(t), color=UPPER_FILL, alpha=FILL_ALPHA, linewidth=0)
    axes.plot(np.cos(t), np.sin(t), color=GREY, linewidth=1.4)


def disk_point(point):
    """Where the hemisphere model draws the pair {p, -p}: the member with z >= 0, seen from above."""
    p = np.asarray(point, dtype=float)
    if p[2] < 0:
        p = -p
    return p[0], p[1]


def two_panels(left_title, right_title, colour, middle=None):
    figure, (left, right) = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw={"wspace": 0.45})
    for axes, title in ((left, left_title), (right, right_title)):
        new_axes(axes, (-1.5, 1.5), (-1.45, 1.55))
        label(axes, 0.0, 1.42, title, colour)
    if middle:
        figure.text(0.5, 0.5, r"$\Rightarrow$", fontsize=FONT_SIZE + 6, color=colour,
                    ha="center", va="center")
        figure.text(0.5, 0.39, middle, fontsize=FONT_SIZE - 2, color=colour, ha="center",
                    va="center")
    return figure, left, right


# ---------- figure 1: the hemisphere model ----------

def draw_hemisphere_model(colour):
    figure, left, right = two_panels(r"$S^2$, pairs $\{x, -x\}$", "hemisphere model", colour,
                                     middle="keep the\nupper member")
    sphere(left)
    x = unit([0.45, -0.7, -0.5])
    y = np.array([1.0, 0.0, 0.0])
    for p, q in ((x, -x), (y, -y)):
        left.plot(*zip(screen(p), screen(q)), color=PAIR, linewidth=1.1, linestyle=(0, (2, 3)))
    dot(left, 0.0, 0.0, GREY)
    for point, text, offset in ((x, r"$x$", (0.16, -0.08)), (-x, r"$-x$", (-0.2, 0.12)),
                                (y, r"$y$", (0.16, 0.0)), (-y, r"$-y$", (-0.3, 0.0))):
        sx, sy = screen(point)
        dot(left, sx, sy, colour, hollow=not visible(point))
        label(left, sx + offset[0], sy + offset[1], text, colour)
    label(left, 0.0, -1.32, "each line through 0 meets $S^2$ in one pair", colour,
          fontsize=FONT_SIZE - 2)

    disk(right)
    dx, dy = disk_point(x)
    dot(right, dx, dy, colour)
    label(right, dx + 0.22, dy + 0.06, r"$-x$", colour)
    for point, text, offset in ((y, r"$y$", (0.18, 0.0)), (-y, r"$-y$", (-0.24, 0.0))):
        dot(right, point[0], point[1], PATH)
        label(right, point[0] + offset[0], point[1] + offset[1], text, PATH)
    label(right, 0.0, -1.32, r"$y$ and $-y$ are one point", PATH, fontsize=FONT_SIZE - 2)
    return figure


# ---------- figure 2: a path that crosses the equator ----------

def crossing_path(count=121):
    """A path from latitude 65 degrees to -65 degrees, turning slightly, crossing the equator at t = 0.5."""
    t = np.linspace(0.0, 1.0, count)
    latitude = np.radians(65.0) * (1.0 - 2.0 * t)
    azimuth = np.radians(-70.0) + 0.7 * (t - 0.5)
    return t, np.stack([np.cos(latitude) * np.cos(azimuth), np.cos(latitude) * np.sin(azimuth),
                        np.sin(latitude)], axis=1)


def draw_crossing(colour):
    figure, left, right = two_panels(r"a path on $S^2$", "its drawing in the disk", colour)
    sphere(left)
    t, points = crossing_path()
    curve_on_sphere(left, points, PATH, arrow_at=0.3)
    crossing = points[len(t) // 2]
    sx, sy = screen(crossing)
    dot(left, sx, sy, colour)
    label(left, sx + 0.2, sy + 0.06, r"$y$", colour)

    disk(right)
    half = len(t) // 2
    upper = np.array([disk_point(p) for p in points[:half + 1]])
    # Below the equator the drawing shows each point's antipode, the crossing point included.
    lower = np.array([(-p[0], -p[1]) for p in points[half:]])
    right.plot(upper[:, 0], upper[:, 1], color=PATH, linewidth=2.2)
    arrow_head(right, upper[:, 0], upper[:, 1], PATH, at=0.5)
    right.plot(lower[:, 0], lower[:, 1], color=PATH, linewidth=2.2)
    arrow_head(right, lower[:, 0], lower[:, 1], PATH, at=0.5)
    y = crossing[:2]
    right.plot([y[0], -y[0]], [y[1], -y[1]], color=GREY, linewidth=1.0, linestyle=(0, (2, 3)))
    for point, text in ((y, r"$y$"), (-y, r"$-y$")):
        dot(right, point[0], point[1], colour)
        label(right, 1.12 * point[0] + 0.18, 1.12 * point[1], text, colour)
    label(right, 0.0, -1.38, "leaves at $y$, goes on from $-y$", colour, fontsize=FONT_SIZE - 2)
    return figure


# ---------- figure 3: half a great circle becomes a loop ----------

def draw_half_circle_loop(colour):
    figure, left, right = two_panels(r"in $S^2$: from $y$ to $-y$", r"in $\mathbb{RP}^2$: a loop",
                                     colour, middle=r"$\pi$")
    sphere(left)
    angle = np.radians(-25.0)
    y = np.array([np.cos(angle), np.sin(angle), 0.0])
    up = np.array([0.0, 0.0, 1.0])
    s = np.linspace(0.0, np.pi, 121)
    points = np.outer(np.cos(s), y) + np.outer(np.sin(s), up)
    curve_on_sphere(left, points, PATH, arrow_at=0.3)
    for point, text, offset in ((y, r"$y$", (0.18, -0.04)), (-y, r"$-y$", (-0.24, 0.04))):
        sx, sy = screen(point)
        dot(left, sx, sy, colour, hollow=not visible(point))
        label(left, sx + offset[0], sy + offset[1], text, colour)
    label(left, 0.0, -1.32, "not closed: it ends somewhere else", colour, fontsize=FONT_SIZE - 2)

    disk(right)
    drawn = np.array([disk_point(p) for p in points])
    right.plot(drawn[:, 0], drawn[:, 1], color=PATH, linewidth=2.2)
    arrow_head(right, drawn[:, 0], drawn[:, 1], PATH, at=0.3)
    for point, text in ((y, r"$y$"), (-y, r"$-y$")):
        dot(right, point[0], point[1], colour)
        label(right, 1.22 * point[0], 1.22 * point[1], text, colour)
    label(right, 0.0, -1.32, "closed: its ends are one point", colour, fontsize=FONT_SIZE - 2)
    return figure


# ---------- figure 4: RP^1 is a circle ----------

def draw_rp1(colour):
    figure, panels = plt.subplots(1, 3, figsize=(9.4, 3.3), gridspec_kw={"wspace": 0.3})
    titles = (r"$S^1$, pairs $\{\varphi, \varphi + \pi\}$", "keep the upper half",
              r"$\mathbb{RP}^1$: a circle")
    for axes, title in zip(panels, titles):
        new_axes(axes, (-1.5, 1.5), (-1.4, 1.55))
        label(axes, 0.0, 1.42, title, colour)
    t = np.linspace(0.0, 2.0 * np.pi, 240)

    first = panels[0]
    first.plot(np.cos(t), np.sin(t), color=GREY, linewidth=1.4)
    for phi in np.radians([30.0, 75.0, 125.0]):
        first.plot([np.cos(phi), -np.cos(phi)], [np.sin(phi), -np.sin(phi)], color=PAIR,
                   linewidth=1.1, linestyle=(0, (2, 3)))
        dot(first, np.cos(phi), np.sin(phi), colour)
        dot(first, -np.cos(phi), -np.sin(phi), colour, hollow=True)
    dot(first, 0.0, 0.0, GREY)

    second = panels[1]
    upper = np.linspace(0.0, np.pi, 120)
    second.plot(np.cos(t), np.sin(t), color=GREY, linewidth=0.9, linestyle=(0, (2, 3)))
    second.plot(np.cos(upper), np.sin(upper), color=PATH, linewidth=2.2)
    for x, text, side in ((1.0, r"$\varphi = 0$", "left"), (-1.0, r"$\varphi = \pi$", "right")):
        dot(second, x, 0.0, colour)
        label(second, x + 0.12 * (1 if side == "left" else -1), 0.12, text, colour,
              fontsize=FONT_SIZE - 1, ha=side)
    second.annotate("", xy=(-0.95, -0.55), xytext=(0.95, -0.55),
                    arrowprops={"arrowstyle": "<->", "color": GREY, "linewidth": 1.0,
                                "connectionstyle": "arc3,rad=0.35", "linestyle": (0, (3, 3))})
    label(second, 0.0, -1.2, "ends identified", colour, fontsize=FONT_SIZE - 2)

    third = panels[2]
    third.plot(np.cos(t), np.sin(t), color=PATH, linewidth=2.2)
    dot(third, 0.0, -1.0, colour)
    label(third, 0.0, -1.25, r"$0 \sim \pi$", colour, fontsize=FONT_SIZE - 1)
    label(third, 0.0, 0.0, r"$\varphi$ from $0$ to $\pi$", colour, fontsize=FONT_SIZE - 1)
    return figure


FIGURES = {
    "rp2-hemisphere-model": draw_hemisphere_model,
    "rp2-crossing-the-equator": draw_crossing,
    "rp2-half-circle-loop": draw_half_circle_loop,
    "rp1-circle": draw_rp1,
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
