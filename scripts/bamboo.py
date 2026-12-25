"""青竹蜂云剑。剑出松间，每趟只斩一整行，从画外折返。"""

from dataclasses import dataclass
from math import ceil

from brush import a, f, group, op, path, rect

# 以剑尖为原点。剑柄、圆格、剑刃都用原画的像素台阶。
PIXEL = 1.75
TIP = 116
AXIS = 7
LENGTH = (TIP + 1) * PIXEL
GUARD = 22


@dataclass(frozen=True)
class Sweep:
    bed: int
    row: int
    y: int
    direction: int
    left: int
    right: int
    start: float
    entry: float
    cut: float
    end: float


@dataclass(frozen=True)
class Tour:
    cuts: dict
    passes: tuple
    rest: float
    period: int
    width: int
    horizon: int

    @property
    def contact(self):
        return self.rest + 2.23

    @property
    def focus(self):
        return self.contact + 3.9


def plan(cells, ranges, pad, tops, width):
    """各行共用一个收草时间。空行不出剑，手机续到下畦时不扫过月份。"""
    compact = len(ranges) > 1
    horizon = tops[0] - (95 if compact else 81)
    cuts, passes = {}, []
    start = 2.52
    for bed, (first, last) in enumerate(ranges):
        rows = [[] for _ in range(7)]
        for (col, row), day in cells.items():
            if first <= col < last and day.count:
                rows[row].append(day.stamp)
        for row, dates in enumerate(rows):
            if not dates:
                continue
            index = len(passes)
            if index and passes[-1].bed != bed:
                start += 0.26
            # 一剑入势，两剑加速，第四剑略缓。翻转只发生在剑身完全离开画面后。
            duration = (0.47, 0.37, 0.33, 0.41)[index % 4] * (0.82 if compact else 1)
            direction = 1 if index % 2 == 0 else -1
            left, right = pad, pad + (last - first) * 20
            speed = (right - left) / duration
            inset, far = (left, width - right) if direction == 1 else (width - right, left)
            entry = start + (inset + 8) / speed
            cut = entry + duration
            end = cut + (far + LENGTH + 45) / speed
            passes.append(
                Sweep(bed, row, tops[bed] + 20 * row + 10, direction, left, right, start, entry, cut, end)
            )
            cuts.update(dict.fromkeys(dates, cut))
            start = end + (0.065, 0.056, 0.16, 0.07)[index % 4]
    rest = round(passes[-1].end + 0.35, 3) if passes else 0
    return Tour(cuts, tuple(passes), rest, ceil(rest + 9.6), width, horizon)


def blade(night):
    """剑身占全长约八成。银白双刃包裹竹青中脊，斜切的竹节向剑尖逐级收细。"""
    ink = "#041b23"
    white = "#f6ffe9"
    jade = "#8cffe0" if night else "#a2ffd2"
    green = "#2cb88c" if night else "#2baa73"
    deep = "#0b564c" if night else "#105d43"
    gold, brass = "#ffed94", "#c98634"
    pixels = []

    def bar(x, y, w, h, color):
        pixels.append(rect(x, y + AXIS, w, h, color))

    # 两缕短剑穗，尾端只留一点鎏金。
    cord = path("M2 -1H-5V-2H-12V-3H-19V-2H-13V-1H-6V0H2Z", green)
    cord += path("M2 0H-6V1H-12V2H-17V3H-12V2H-5V1H2Z", jade)
    cord += rect(-5, -1, 2, 2, gold)
    pixels.append(group(cord, f'transform="translate(0 {AXIS})"'))
    # 环首、编绳短柄、椭圆金边剑格。
    bar(0, -3, 4, 7, ink)
    bar(1, -2, 3, 5, gold)
    bar(2, -1, 2, 3, deep)
    bar(3, -3, 2, 7, ink)
    bar(3, -2, 1, 5, brass)
    bar(4, -2, 14, 5, ink)
    bar(4, -1, 14, 3, deep)
    for x in range(4, 17, 3):
        bar(x, -1, 2, 1, jade)
        bar(x + 1, 0, 1, 1, green)
        bar(x + 2, 1, 1, 1, "#329870")
    # 剑格两肩向柄端收成一对竹叶状云翼，轮廓在小尺寸下仍与刃口分明。
    wings = [(14, 7, 5), (16, 6, 5), (17, 5, 6), (18, 4, 6)]
    for sign in [-1, 1]:
        for x, y, n in wings:
            bar(x - 1, sign * y - 1, n + 2, 3, ink)
        for x, y, n in wings:
            bar(x, sign * y, n, 1, deep if y % 2 == 1 else green)
            bar(x + n - 2, sign * y, 2, 1, brass if sign > 0 else gold)
            bar(x, sign * y, 2, 1, jade if sign < 0 else green)
    bar(16, -3, 3, 7, ink)
    bar(17, -2, 1, 5, brass)
    bar(18, -5, 5, 11, ink)
    bar(19, -5, 3, 11, deep)
    bar(20, -5, 2, 11, brass)
    bar(20, -5, 1, 11, gold)
    bar(19, -2, 5, 5, ink)
    bar(20, -2, 3, 5, brass)
    bar(19, -1, 5, 3, gold)
    bar(20, -1, 3, 3, deep)
    bar(21, -1, 1, 2, jade)
    # 刃口的亮面宽一像素，锋尖最后一像素落在运动原点。
    bar(23, -3, 80, 7, ink)
    bar(103, -1, 12, 3, ink)
    for x, end, half in [(23, 41, 4), (41, 84, 3), (84, 104, 2), (104, 114, 1), (114, 116, 0)]:
        n = end - x
        bar(x, -half - 1, n, half * 2 + 3, ink)
        bar(x, -half, n, half * 2 + 1, deep)
        bar(x, -half, n, 1, white)
        if half:
            bar(x, half, n, 1, jade)
        if half >= 2:
            bar(x, 1 - half, n, half - 1, green)
            bar(x, 1, n, 1, "#188665")
    for x, h in [(29, 3), (41, 2), (56, 2), (73, 2), (91, 1)]:
        bar(x, -h, 1, h, jade)
        bar(x + 1, 0, 1, 1, green)
        bar(x, 1, 1, h, green)
    bar(23, -2, 2, 5, brass)
    bar(24, -2, 1, 5, gold)
    bar(25, -1, 4, 3, deep)
    bar(25, 0, 6, 1, jade)
    bar(104, 0, 7, 1, green)
    bar(112, 0, 5, 1, white)
    return group(
        "".join(pixels),
        f'data-weapon="青竹蜂云剑" transform="scale({PIXEL}) translate(-{TIP + 0.5} -{AXIS + 0.5})"',
    )


def sword_light(leg, t, night):
    """刃后拖出一线剑气，剑尖掠出行末时整线一闪即收。"""
    d = leg.direction
    x = leg.left if d == 1 else leg.right
    w = leg.right - leg.left
    at = leg.cut
    hue = "#60ebd4" if night else "#82efaa"
    grow = a("scale", t, [(leg.entry, (0, 1)), (at, (1, 1))])
    # 收锋时向两侧散出极细的余光，不给每株草再画刻痕。
    flare = op(
        t,
        [
            (leg.entry, 0),
            (leg.entry + 0.045, 0.41),
            (at - 0.025, 0.57),
            (at + 0.024, 0.97),
            (at + 0.115, 0.39),
            (at + 0.24, 0),
        ],
    )
    span = a("scale", t, [(at - 0.015, (1, 0.55)), (at + 0.044, (1, 1.2)), (at + 0.2, (1, 0.2))])
    track = path(f"M0 0L{w * 0.21} -3H{w * 0.92}L{w} 0L{w * 0.9} 4H{w * 0.18}Z", hue, 'opacity=".25"')
    track += rect(0, -1, w, 2, "#ddfff1")
    track += rect(w * 0.07, 3, w * 0.72, 1, hue, 'opacity=".68"')
    track += path(
        f"M{w * 0.26} 0L{w * 0.66} -1.8L{w} 0L{w * 0.66} 1.8Z",
        "#ffffbc",
        'opacity="0"',
        op(t, [(at - 0.025, 0), (at + 0.028, 1), (at + 0.118, 0)]),
    )
    return group(
        group(group(track, "", span), "", grow),
        f'data-sweep="{leg.bed}-{leg.row}" data-strike="{f(at)}" data-direction="{d}" '
        f'opacity="0" transform="translate({x} {leg.y}) scale({d} 1)"',
        flare,
    )


def render(tour, night):
    """同一柄剑先从松下出鞘，掠过云海，然后左右交替横贯整行。"""
    if not tour.passes:
        return ""
    t, w, h = tour.period, tour.width, tour.horizon
    # 在山间先给出一个看得清轮廓的斜侧面。出画后才换向，药田内始终平飞。
    x = w * (0.24 if w < 750 else 0.354)
    motion = [
        (0.64, (w * 0.65, h * 0.57)),
        (0.88, (w * 0.553, h * 0.631)),
        (1.13, (x + 54, h * 0.77)),
        (1.39, (x + 10, h * 0.795)),
        (1.64, (x, h * 0.78)),
        (1.885, (x - 10, h * 0.79)),
        (2.04, (x - 42, h * 0.81)),
        (2.17, (x * 0.53, h * 0.855)),
        (2.38, (-LENGTH - 60, h * 0.944)),
    ]
    angles = [(0.64, -26), (1.16, -17), (1.48, -13), (1.92, -11), (2.17, -6), (2.38, 0)]
    scales = [(0.64, (-0.24, 0.24)), (1.12, (-0.93, 0.93)), (1.49, (-1.04, 1.04)), (2.16, (-1, 1))]
    visibility = [(0.64, 0), (0.83, 1), (2.33, 1), (2.38, 0)]
    tracks = []
    for leg in tour.passes:
        d = leg.direction
        start = -8 if d == 1 else w + 8
        stop = w + LENGTH + 45 if d == 1 else -LENGTH - 45
        motion.extend([(leg.start, (start, leg.y)), (leg.end, (stop, leg.y))])
        scales.extend([(leg.start, (d, 1)), (leg.end, (d, 1))])
        visibility.extend([(leg.start, 0), (leg.start + 0.006, 1), (leg.end - 0.012, 1), (leg.end, 0)])
        tracks.append(sword_light(leg, t, night))
    # 侧光随剑身流动。剑柄之后两缕风痕只在高速段出现。
    glint = path("M-152 -6H-121L-108 -5H-144Z", "#ffffed")
    gleam = op(t, [(1.05, 0), (1.37, 0.9), (1.7, 0)])
    skate = a("translate", t, [(1.05, (-5, 0)), (1.7, (95, 2.2))])
    streaks = path("M-190 -3H-242L-317 -4H-241L-190 -6Z", "#88ffd7")
    streaks += path("M-191 2H-240L-283 4H-213Z", "#ffdc7b")
    streaks += path("M-174 7H-252L-223 9H-194Z", "#67ceba")
    wind = op(t, [(1.91, 0), (2.2, 0.78), (tour.rest - 0.32, 0.78), (tour.rest, 0)])
    art = group(streaks, 'opacity="0"', wind) + blade(night) + group(glint, 'opacity="0"', gleam + skate)
    body = group(group(art, "", a("scale", t, scales)), "", a("rotate", t, angles))
    return "".join(tracks) + group(
        body, 'data-scene="bamboo-sword" opacity="0"', a("translate", t, motion) + op(t, visibility)
    )
