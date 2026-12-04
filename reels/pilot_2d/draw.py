"""Reusable ASS drawing methods for 1080x1920 2D Shorts.

Times are centiseconds. Each Beat collects Dialogue lines for one narration beat;
offsets passed to drawing methods are relative to the beat's start.
"""

import textwrap

PAPER = "101724"
PANEL = "19263B"
GRID = "273753"
INK = "FFF7E6"
MINT = "7EF2BA"
AMBER = "FFD083"
RED = "FF806D"
MUTED = "ADC0DD"

# The diagram panel every series draws inside.
PANEL_BOX = (72, 636, 880, 583)


def ass_time(centiseconds):
    minutes, tail = divmod(centiseconds, 6000)
    seconds, fraction = divmod(tail, 100)
    return f"{minutes // 60}:{minutes % 60:02}:{seconds:02}.{fraction:02}"


def color(rgb):
    return f"&H{rgb[4:6]}{rgb[2:4]}{rgb[:2]}&"


def safe_text(value):
    return value.replace("\\", "＼").replace("{", "｛").replace("}", "｝").replace("\n", r"\N")


def box_path(width, height):
    return f"m 0 0 l {width} 0 {width} {height} 0 {height}"


class Beat:
    def __init__(self, start, end):
        self.start, self.end = start, end
        self.length = end - start
        self.lines = []

    def _window(self, at, until):
        """Convert beat-relative offsets to absolute times, clamped to the beat."""
        begin = self.start + max(0, at)
        finish = self.end if until is None else self.start + min(until, self.length)
        return begin, finish

    # Primitives -------------------------------------------------------------

    def event(self, layer, tags, value, style="Text", begin=None, finish=None):
        begin = self.start if begin is None else begin
        finish = self.end if finish is None else finish
        self.lines.append(
            f"Dialogue: {layer},{ass_time(begin)},{ass_time(finish)},"
            f"{style},,0,0,0,,{{{tags}}}{value}"
        )

    def rect(self, x, y, width, height, fill, layer=1, at=0, until=None, extra=""):
        begin, finish = self._window(at, until)
        self.event(layer, rf"\pos({x},{y})\1c{color(fill)}{extra}\p1", box_path(width, height),
                   begin=begin, finish=finish)

    def text(self, x, y, value, size, fill, style="Text", align=7, at=0, until=None, layer=5, extra=""):
        begin, finish = self._window(at, until)
        self.event(layer, rf"\an{align}\pos({x},{y})\fs{size}\1c{color(fill)}{extra}", safe_text(value),
                   style, begin=begin, finish=finish)

    def actor(self, x0, y0, x1, y1, offset, finish, fill, size=47):
        """A square that moves from (x0, y0) to (x1, y1) between two beat offsets."""
        duration = finish - offset
        finish = min(finish, self.length)
        self.event(4, rf"\move({x0},{y0},{x1},{y1},0,{duration * 10})\1c{color(fill)}\p1",
                   box_path(size, size), begin=self.start + offset, finish=self.start + finish)

    # Composite elements -----------------------------------------------------

    def card(self, x, y, width, height, value, fill=GRID, ink=INK, size=96, at=0, until=None,
             move=None, layer=4, extra=""):
        """A filled card with centered text. move=(dx, dy, t0, t1) slides it by an offset
        between two times relative to the card's first frame."""
        begin, finish = self._window(at, until)
        cx, cy = x + width // 2, y + height // 2
        if move:
            dx, dy, t0, t1 = move
            shape_pos = rf"\move({x},{y},{x + dx},{y + dy},{t0 * 10},{t1 * 10})"
            text_pos = rf"\move({cx},{cy},{cx + dx},{cy + dy},{t0 * 10},{t1 * 10})"
        else:
            shape_pos, text_pos = rf"\pos({x},{y})", rf"\pos({cx},{cy})"
        self.event(layer, rf"{shape_pos}\1c{color(fill)}{extra}\p1", box_path(width, height),
                   begin=begin, finish=finish)
        self.event(layer + 1, rf"\an5{text_pos}\fs{size}\1c{color(ink)}{extra}", safe_text(str(value)),
                   begin=begin, finish=finish)

    def number_line(self, x, y, width, low, high, ticks, fill=MUTED, at=0, until=None):
        """A horizontal axis with labelled ticks; returns a value -> x mapping."""
        def place(value):
            return round(x + (value - low) * width / (high - low))

        self.rect(x, y, width, 4, fill, 3, at, until)
        for value in ticks:
            self.rect(place(value) - 2, y - 14, 4, 32, fill, 3, at, until)
            self.text(place(value), y + 34, fmt(value), 30, fill, "Mono", 8, at, until)
        return place

    def dot(self, x, y, fill, size=34, at=0, until=None, move=None, layer=4):
        """A square data point centered on (x, y). move=(dx, dy, t0, t1) slides it."""
        begin, finish = self._window(at, until)
        left, top = x - size // 2, y - size // 2
        if move:
            dx, dy, t0, t1 = move
            pos = rf"\move({left},{top},{left + dx},{top + dy},{t0 * 10},{t1 * 10})"
        else:
            pos = rf"\pos({left},{top})"
        self.event(layer, rf"{pos}\1c{color(fill)}\p1", box_path(size, size), begin=begin, finish=finish)

    def marker(self, x, y, label, fill, at=0, until=None, move=None, height=90):
        """A vertical pointer with a label above it, optionally sliding sideways."""
        begin, finish = self._window(at, until)
        if move:
            dx, t0, t1 = move
            bar = rf"\move({x - 3},{y - height},{x - 3 + dx},{y - height},{t0 * 10},{t1 * 10})"
            tag = rf"\move({x},{y - height - 10},{x + dx},{y - height - 10},{t0 * 10},{t1 * 10})"
        else:
            bar, tag = rf"\pos({x - 3},{y - height})", rf"\pos({x},{y - height - 10})"
        self.event(4, rf"{bar}\1c{color(fill)}\p1", box_path(6, height), begin=begin, finish=finish)
        self.event(5, rf"\an2{tag}\fs34\1c{color(fill)}", safe_text(label), "Mono", begin, finish)

    # Shared layout ----------------------------------------------------------

    def top(self, kicker, headline, chapter, label):
        x, y, width, height = PANEL_BOX
        self.rect(0, 0, 1080, 1920, PAPER, 0)
        self.rect(72, 156, 56, 5, MINT)
        self.text(72, 186, kicker, 34, MINT, "Mono")
        self.text(72, 291, headline, 91, INK)
        self.text(74, 553, chapter, 35, MUTED, "Mono")
        self.rect(x, y, width, height, PANEL)
        for line_y in (778, 864, 950, 1036, 1122):
            self.rect(100, line_y, 824, 2, GRID, 2)
        self.text(111, 681, label, 35, MINT, "Mono")

    def bottom(self, stat, number, count, narration):
        self.text(512, 1170, stat, 35, INK, "Mono", 8)
        for idx in range(count):
            self.rect(72 + idx * 132, 1294, 111, 5, MINT if idx <= number else GRID)
        self.text(72, 1338, f"{number + 1:02} / {count:02}", 30, MUTED, "Mono")
        self.captions(narration)

    def captions(self, narration):
        """Short caption lines timed by word count across the spoken part of the beat."""
        words = narration.split()
        chunks = textwrap.wrap(narration, width=34, break_long_words=False)
        spoken_end = self.end - 60
        offset = 0
        for i, chunk in enumerate(chunks):
            begin = self.start + (spoken_end - self.start) * offset // len(words)
            offset += len(chunk.split())
            finish = self.end if i == len(chunks) - 1 else self.start + (spoken_end - self.start) * offset // len(words)
            self.event(5, rf"\pos(72,1441)\fs52\1c{color(INK)}", safe_text(chunk), begin=begin, finish=finish)


def fmt(value):
    """Format a number without a trailing .0 and with at most two decimals."""
    value = round(value, 2)
    return str(int(value)) if value == int(value) else f"{value:g}"
