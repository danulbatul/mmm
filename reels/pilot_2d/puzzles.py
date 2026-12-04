"""Data-puzzle scenes. Every number on screen and in narration comes from the episode's inputs."""

import math
import statistics

from draw import AMBER, GRID, INK, MINT, PAPER, RED, fmt

CARD_Y, CARD_H, CARD_GAP, ROW_WIDTH = 760, 160, 24, 796
LINE_X, LINE_Y, LINE_W = 150, 1080, 724


def late_value_values(episode):
    """Inputs: sorted odd-length 'values' and 'replace': [old, new]. One value changes."""
    before = episode["values"]
    old, new = episode["replace"]
    if before != sorted(before) or len(before) % 2 == 0 or old not in before:
        raise ValueError("late-value needs sorted values of odd length that contain the old value")
    index = before.index(old)
    after = before[:index] + [new] + before[index + 1:]
    if after != sorted(after):
        raise ValueError("the replacement must keep the values sorted")
    words = [fmt(v) for v in before]
    return {
        "n": len(before), "index": index, "old": fmt(old), "new": fmt(new),
        "values0": ", ".join(words[:-1]) + " and " + words[-1],
        "sum0": fmt(sum(before)), "sum1": fmt(sum(after)),
        "mean0": fmt(statistics.mean(before)), "mean1": fmt(statistics.mean(after)),
        "median0": fmt(statistics.median(before)), "median1": fmt(statistics.median(after)),
        "_before": before, "_after": after,
    }


def card_slots(count):
    width = (ROW_WIDTH - CARD_GAP * (count - 1)) // count
    left = 512 - (width * count + CARD_GAP * (count - 1)) // 2
    return [(left + i * (width + CARD_GAP), width) for i in range(count)], width


def late_value_scene(b, scene, episode):
    v = late_value_values(episode)
    before, after, index = v["_before"], v["_after"], v["index"]
    slots, width = card_slots(len(before))
    middle = len(before) // 2
    size = 96 if width >= 120 else 72

    def row(values, skip=None, changed_fill=None):
        for i, (x, _) in enumerate(slots):
            if i == skip:
                continue
            fill = changed_fill if (changed_fill and i == index) else GRID
            ink = PAPER if fill != GRID else INK
            b.card(x, CARD_Y, width, CARD_H, fmt(values[i]), fill, ink, size)

    def highlight_middle(at, caption=True):
        x, _ = slots[middle]
        b.rect(x - 8, CARD_Y - 8, width + 16, CARD_H + 16, MINT, 3, at=at)
        if caption:
            b.text(x + width // 2, CARD_Y + CARD_H + 24, "MIDDLE", 30, MINT, "Mono", 8, at=at)

    high = 5 * math.ceil(max(after) / 5)

    def axis():
        return b.number_line(LINE_X, LINE_Y, LINE_W, 0, high, range(0, high + 1, 5))

    mean0, mean1 = statistics.mean(before), statistics.mean(after)
    median1 = statistics.median(after)

    if scene == "cards":
        row(before)
        highlight_middle(150)
    elif scene == "replace":
        row(before, skip=index)
        x, _ = slots[index]
        # The old value sinks and fades, then the new one drops into the same slot.
        b.card(x, CARD_Y, width, CARD_H, fmt(before[index]), GRID, INK, size, at=0, until=120,
               move=(0, 70, 50, 120), extra=r"\fad(0,500)")
        b.card(x, CARD_Y - 240, width, CARD_H, fmt(after[index]), RED, PAPER, size, at=120,
               move=(0, 240, 0, 30))
    elif scene == "mean":
        row(after, changed_fill=RED)
        place = axis()
        b.marker(place(mean0), LINE_Y, "MEAN", AMBER, move=(place(mean1) - place(mean0), 60, 160))
    elif scene == "median":
        row(after, changed_fill=RED)
        highlight_middle(0, caption=False)
        place = axis()
        b.marker(place(mean1), LINE_Y, "MEAN", AMBER)
        b.marker(place(median1), LINE_Y, "MEDIAN", MINT, at=80, height=40)
    else:
        raise ValueError(f"unknown late-value scene: {scene}")
