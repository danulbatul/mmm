"""Number-line episodes: one value moving the mean, the midpoint of an even-size set,
and two distributions that share a mean. All numbers come from the episode inputs."""

import math
import statistics

from draw import AMBER, GRID, INK, MINT, RED, fmt
from puzzles import CARD_H, CARD_Y, card_slots

LINE_X, LINE_W = 150, 724
DOT = 34


def words(values):
    items = [fmt(v) for v in values]
    return ", ".join(items[:-1]) + " and " + items[-1]


def axis_for(b, values, y, at=0):
    """Draw a number line from 0 that fits the values: 0-10 by 1, else multiples of 5."""
    top = max(values)
    step = 1 if top <= 10 else 5
    high = 10 if top <= 10 else step * math.ceil(top / step)
    return b.number_line(LINE_X, y, LINE_W, 0, high, range(0, high + 1, step), at=at)


def stack_dots(b, place, values, y, fill, at=0):
    """Dot plot above a line; equal values stack upward."""
    seen = {}
    for value in values:
        level = seen.get(value, 0)
        seen[value] = level + 1
        b.dot(place(value), y - DOT // 2 - 8 - level * (DOT + 6), fill, DOT, at=at)


# Move one value ------------------------------------------------------------

MOVE_Y = 1060


def move_mean_values(episode):
    before = sorted(episode["values"])
    old, new = episode["move"]
    if old not in before:
        raise ValueError("move-mean: the moved value must be in values")
    after = list(before)
    after[after.index(old)] = new
    n = len(before)
    mean0, mean1 = statistics.mean(before), statistics.mean(after)
    if not math.isclose(mean1 - mean0, (new - old) / n):
        raise AssertionError("mean shift must equal change / count")
    return {"values0": words(before), "n": n, "old": fmt(old), "new": fmt(new),
            "delta": fmt(abs(new - old)), "shift": fmt(abs(new - old) / n),
            "mean0": fmt(mean0), "mean1": fmt(mean1),
            "_before": before, "_after": after, "_old": old, "_new": new}


def move_mean_scene(b, scene, episode):
    v = move_mean_values(episode)
    before, after, old, new = v["_before"], v["_after"], v["_old"], v["_new"]
    mean0, mean1 = statistics.mean(before), statistics.mean(after)
    place = axis_for(b, after, MOVE_Y)
    rest = list(before)
    rest.remove(old)
    stack_dots(b, place, rest, MOVE_Y, INK)
    dot_y = MOVE_Y - DOT // 2 - 8
    if scene == "dots":
        b.dot(place(old), dot_y, INK)
        b.marker(place(mean0), MOVE_Y, "MEAN", AMBER, at=120, height=130)
    elif scene == "move":
        b.dot(place(old), dot_y, RED, move=(place(new) - place(old), 0, 40, 140))
        b.marker(place(mean0), MOVE_Y, "MEAN", AMBER, height=130)
    elif scene == "shift":
        b.dot(place(new), dot_y, RED)
        b.marker(place(mean0), MOVE_Y, "MEAN", AMBER, height=130,
                 move=(place(mean1) - place(mean0), 60, 160))
    else:
        raise ValueError(f"unknown move-mean scene: {scene}")


# Even-size median ----------------------------------------------------------

PAIR_LINE_Y = 1080


def even_median_values(episode):
    values = episode["values"]
    if values != sorted(values) or len(values) % 2:
        raise ValueError("even-median needs sorted values of even length")
    lo, hi = values[len(values) // 2 - 1], values[len(values) // 2]
    median = statistics.median(values)
    assert median == (lo + hi) / 2
    return {"values0": words(values), "n": len(values), "lo": fmt(lo), "hi": fmt(hi),
            "pairsum": fmt(lo + hi), "median": fmt(median),
            "_values": values, "_lo": lo, "_hi": hi, "_median": median}


def even_median_scene(b, scene, episode):
    v = even_median_values(episode)
    values = v["_values"]
    slots, width = card_slots(len(values))
    size = 96 if width >= 120 else 72
    pair = {len(values) // 2 - 1, len(values) // 2}
    for i, (x, _) in enumerate(slots):
        lit = scene != "cards" and i in pair
        if lit:
            b.rect(x - 8, CARD_Y - 8, width + 16, CARD_H + 16, MINT, 3)
        b.card(x, CARD_Y, width, CARD_H, fmt(values[i]), GRID, INK, size)
    if scene == "cards":
        # Point at the gap where a single middle card would be.
        gap_x = (slots[len(values) // 2 - 1][0] + width + slots[len(values) // 2][0]) // 2
        b.rect(gap_x - 2, CARD_Y - 20, 4, CARD_H + 40, AMBER, 3, at=120)
        b.text(gap_x, CARD_Y + CARD_H + 30, "MIDDLE?", 30, AMBER, "Mono", 8, at=120)
    elif scene == "pair":
        place = axis_for(b, values, PAIR_LINE_Y, at=60)
        b.marker(place(v["_lo"]), PAIR_LINE_Y, v["lo"], MINT, at=60)
        b.marker(place(v["_hi"]), PAIR_LINE_Y, v["hi"], MINT, at=60)
    elif scene == "midpoint":
        place = axis_for(b, values, PAIR_LINE_Y)
        b.marker(place(v["_lo"]), PAIR_LINE_Y, v["lo"], MINT)
        b.marker(place(v["_hi"]), PAIR_LINE_Y, v["hi"], MINT)
        b.marker(place(v["_median"]), PAIR_LINE_Y, v["median"], AMBER, at=80, height=40)
    else:
        raise ValueError(f"unknown even-median scene: {scene}")


# Same mean, different spread ------------------------------------------------

A_Y, B_Y = 900, 1080


def same_mean_values(episode):
    a, b = sorted(episode["a"]), sorted(episode["b"])
    mean_a, mean_b = statistics.mean(a), statistics.mean(b)
    if not math.isclose(mean_a, mean_b):
        raise ValueError("same-mean: the two groups must share a mean")
    return {"valuesA": words(a), "valuesB": words(b), "meanA": fmt(mean_a), "meanB": fmt(mean_b),
            "spanA": fmt(a[-1] - a[0]), "spanB": fmt(b[-1] - b[0]), "_a": a, "_b": b, "_mean": mean_a}


def same_mean_scene(b, scene, episode):
    v = same_mean_values(episode)
    a, bb, mean = v["_a"], v["_b"], v["_mean"]
    both = a + bb
    show_b = scene != "rowA"
    place = axis_for(b, both, A_Y)
    b.text(96, A_Y - 22, "A", 40, MINT, "Mono", 4)
    stack_dots(b, place, a, A_Y, MINT)
    if show_b:
        axis_for(b, both, B_Y)
        b.text(96, B_Y - 22, "B", 40, RED, "Mono", 4)
        stack_dots(b, place, bb, B_Y, RED, at=60 if scene == "rowB" else 0)
    if scene in {"means", "spread"}:
        # One mean line through both rows.
        b.rect(place(mean) - 2, 760, 4, B_Y - 760, AMBER, 3, at=40 if scene == "means" else 0)
        b.text(place(mean), 752, f"MEAN {v['meanA']}", 32, AMBER, "Mono", 2,
               at=40 if scene == "means" else 0)
    elif scene == "rowA":
        b.text(place(mean), A_Y - 120, f"MEAN {v['meanA']}", 32, AMBER, "Mono", 2, at=120)
    if scene == "spread":
        for values, y, fill in ((a, A_Y, MINT), (bb, B_Y, RED)):
            b.rect(place(values[0]), y - 4, place(values[-1]) - place(values[0]), 12, fill, 3, at=60)
    if scene not in {"rowA", "rowB", "means", "spread"}:
        raise ValueError(f"unknown same-mean scene: {scene}")
