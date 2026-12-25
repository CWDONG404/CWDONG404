"""青竹蜂云剑。按周决定折返方向，剑尖和每株灵草共用同一组落点。"""

import re
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from math import asin, atan2, ceil, degrees, hypot, pi, sin

from brush import a, f, group, line, op, path


@dataclass(frozen=True)
class Target:
    stamp: date
    x: int
    y: int
    bed: int
    row: int


@dataclass(frozen=True)
class Pass:
    start: float
    end: float
    frames: tuple  # (时刻, 剑尖 x, 剑尖 y, 朝向, 比例)


@dataclass(frozen=True)
class Tour:
    cuts: dict
    passes: tuple
    rest: float
    period: float

    @property
    def contact(self):
        return self.rest + 2.23

    @property
    def focus(self):
        return self.contact + 3.9


def order(weeks):
    """左到右经过每个活跃周，用两个可能的出口求最短路线。末剑落在最近活跃日。"""
    states = [(0.0, [])]
    for week in weeks:
        if not week:
            continue
        choices = []
        for seq in (week, week[::-1]):

            def cost(state, first=seq[0]):
                length, stops = state
                if not stops:
                    return length
                prev = stops[-1]
                return length + hypot(prev.x - first.x, prev.y - first.y)

            best = min(states, key=cost)
            choices.append((cost(best), best[1] + seq))
        # 同一周之内的距离固定，最远行只经过一次。
        states = choices
    return states[0][1]


def layout(cells, ranges, pad, tops):
    """保留页面真实的床位。手机的两畦分别规划，换行时不会扫过月份。"""
    result = []
    for bed, (start, end) in enumerate(ranges):
        weeks = [[] for _ in range(end - start)]
        for (col, row), day in sorted(cells.items()):
            if day.count and start <= col < end:
                weeks[col - start].append(
                    Target(day.stamp, pad + 20 * (col - start) + 10, tops[bed] + 20 * row + 10, bed, row)
                )
        targets = order(weeks)
        if targets:
            result.append(targets)
    return result


def ease(u):
    return u * u * (3 - 2 * u)


def arc(p, q, u, top):
    """跨周时从列间穿行，长距离越过空白周时略微起伏。"""
    x, y = p
    dx, dy = q[0] - x, q[1] - y
    if not dx:
        return x, y + dy * u
    # 相邻列而两行相隔较远时，先离开旧列，再在列间升降，避免擦到下一株。
    if dx <= 21 and abs(dy) > 21:
        s = u - 0.5
        return x + dx * (0.5 + 3.2 * s**3 + 0.2 * s), y + dy * ease(u)
    loft = min(23, max(0, (dx - 43) * 0.14))
    mid = (y + q[1]) / 2
    sign = 1 if mid < top + 58 else -1
    return x + dx * u, y + dy * (0.42 * u + 0.58 * ease(u)) + sign * loft * sin(pi * u) ** 2


def flight(knots, top):
    """细分剑尖弧线。剑柄有惯性，转弯稍晚，并在药畦的边缘收平。"""
    samples = []
    for (ta, xa, ya), (tb, xb, yb) in pairwise(knots):
        n = max(2, ceil((tb - ta) * 29))
        for i in range(n):
            u = i / n
            x, y = arc((xa, ya), (xb, yb), u, top)
            samples.append((ta + (tb - ta) * u, x, y))
    samples.append(knots[-1])
    frames = []
    desired = []
    lo = 0
    hi = 0
    for j, (t, x, y) in enumerate(samples):
        # 取剑尖前后的一小段弦，预判下一次转向，后方留出更多手柄惯性。
        while lo + 1 < j and samples[lo + 1][0] < t - 0.185:
            lo += 1
        while hi < len(samples) - 1 and samples[hi][0] < t + 0.08:
            hi += 1
        _, px, py = samples[lo]
        _, nx, ny = samples[hi]
        desired.append(degrees(atan2(ny - py, max(16, nx - px))))
    # 顺逆两遍约束角速度。提前给下一次急转弯留余量，剑首不扫到月份文字。
    limits = []
    desired_angles = []
    for j, (t, x, y) in enumerate(samples):
        down = degrees(asin(min(0.91, max(0.025, (y - top - 1.5) / 99))))
        up = degrees(asin(min(0.91, max(0.025, (top + 138.5 - y) / 99))))
        nearby = [
            (desired[k], max(0, 1 - abs(t - samples[k][0]) / 0.16))
            for k in range(max(0, j - 7), min(len(samples), j + 8))
        ]
        desired_angles.append(sum(v * w for v, w in nearby) / sum(w for v, w in nearby))
        limits.append((-up, down))
    # 反推能在下一帧安全抵达的角度区间，再向前选最贴近轨迹的角度。
    turn_speed = 345
    for i in range(len(limits) - 2, -1, -1):
        bound = turn_speed * (samples[i + 1][0] - samples[i][0])
        lo, hi = limits[i]
        limits[i] = max(lo, limits[i + 1][0] - bound), min(hi, limits[i + 1][1] + bound)
    angles = []
    for i, ((lo, hi), target) in enumerate(zip(limits, desired_angles)):
        if i:
            bound = turn_speed * (samples[i][0] - samples[i - 1][0])
            lo = max(lo, angles[-1] - bound)
            hi = min(hi, angles[-1] + bound)
        angles.append(max(lo, min(hi, target)))
    for (t, x, y), angle in zip(samples, angles):
        size = 0.59 + 0.41 * ease(min(1, max(0, (x - 45) / 59)))
        frames.append((t, x, y, angle, size))
    return Pass(knots[0][0], knots[-1][0], tuple(frames))


def plan(cells, ranges, pad, tops, width):
    """稀疏日历飞越空周，密集日历适度加速。用最后一趟出画时间触发凝露。"""
    beds = layout(cells, ranges, pad, tops)

    def seconds(d):
        # 近距离逐株可辨，远距离御剑加速。
        return 0.120 + 0.063 * (d / 20) ** 0.85

    budget = []
    for stops in beds:
        budget.append([seconds(hypot(a.x - b.x, a.y - b.y)) for a, b in pairwise(stops)])
    ratio = min(1, 24 / max(1, sum(map(sum, budget))))
    t = 0.67
    cuts = {}
    passes = []
    for index, (stops, deltas) in enumerate(zip(beds, budget)):
        head, tail = stops[0], stops[-1]
        # 贡献集中在末几个月时不让前面的大段空格拖慢出剑。
        start = max(-12, head.x - 244) if index == 0 else -12
        first = t + seconds(head.x - start) + 0.16
        knots = [(t, start, head.y), (first, head.x, head.y)]
        t = first
        cuts[head.stamp] = t
        for p, dt in zip(stops[1:], deltas):
            t += dt * ratio
            knots.append((t, p.x, p.y))
            cuts[p.stamp] = t
        end = width + 68 if index + 1 < len(beds) else min(width + 68, tail.x + 164)
        t += seconds(end - tail.x) + 0.11
        knots.append((t, end, tail.y))
        passes.append(flight(knots, tops[head.bed]))
        t += 0.04
    # 尾迹完全消散以后，小瓶才会开始发亮。空日历只保留环境。
    rest = round(t + 0.08, 3)
    return Tour(cuts, tuple(passes), rest, ceil(rest + 9.6))


# 侧视的 51 × 13 像素原画。左端为剑首，右端最后一枚浅色像素是命中点。
# X 画轮廓，s/g/e/G/T 画墨竹和缠丝，K/O/o 只落在圆护手与剑首。
SPRITE = (
    "...................XX..............................",
    "..................XKKX.............................",
    ".................XGTeKXXXXXXXXXXXX.................",
    ".XX.XXXXXXXXXXXXXXgseKXWWWWWWWWWWWXXXXXXXXX........",
    "XKGXTggTggTggTggTXgseKXGGGGGGGGGGGWWWWWWWWWXXXXX...",
    "XTgXeGseGseGseGseXGoOGXeeeeeGeeeeeGeeeeeGeeWWWWWXXX",
    "XKoXGssGssGssGssGXgOKGXssssGsssssGsssssGssssGsssWWW",
    "XKgXssGssGssGssGsXGoOGXgggggGgggggGgggggGggTTTTTXXX",
    "XOGXXXXXXXXXXXXXXXgseGXeeeeeeeeeeeTTTTTTTTTXXXXX...",
    ".XX..............XgseOXTTTTTTTTTTTXXXXXXXXX........",
    ".................XgseOXXXXXXXXXXXX.................",
    "..................XOOX.............................",
    "...................XX..............................",
)


def blade(night):
    """按同色像素合并横段，保留像素台阶。只绘制一把剑，不需要额外的图片文件。"""
    palette = {
        "X": "#041d22",
        "s": "#083930",
        "g": "#105c42",
        "e": "#248656",
        "G": "#5dbc84",
        "T": "#94efc5" if night else "#a3f2bb",
        "K": "#ffed92",
        "O": "#d69337",
        "o": "#ecba62",
        "W": "#f2ffe0",
    }
    pixels = {key: [] for key in palette}
    outline = []
    for y, row in enumerate(SPRITE):
        x = 0
        while x < len(row):
            end = x + 1
            while end < len(row) and row[end] == row[x]:
                end += 1
            if row[x] != ".":
                pixels[row[x]].append(f"M{x} {y}h{end - x}v1H{x}Z")
            x = end
        for run in re.finditer(r"[^.]+", row):
            outline.append(f"M{run.start()} {y}h{len(run[0])}v1H{run.start()}Z")
    # 完整底色填平旋转后相邻色块的抗锯齿接缝。小屏保留浅色双刃线。
    silhouette = path("".join(outline), palette["X"])
    inks = "".join(
        path("".join(runs), palette[key], f'stroke="{palette[key]}" stroke-width=".10"')
        for key, runs in pixels.items()
        if key != "X"
    )
    sword = group(silhouette + inks, 'transform="scale(1.95) translate(-50.5 -6.5)" data-weapon="青竹蜂云剑"')
    return sword


def wake(leg, t):
    """只照亮刃尖刚走过的一小段弧线，长度按弧长计算，不会抄近路穿过药草。"""
    d = 0
    steps = [(leg.start, 0)]
    points = [(p[1], p[2]) for p in leg.frames]
    for prev, now in pairwise(leg.frames):
        d += hypot(now[1] - prev[1], now[2] - prev[2])
        steps.append((now[0], d))
    span = min(0.42, 64 / d)
    wave = a("stroke-dashoffset", t, [(s, span - distance / d) for s, distance in steps])
    alpha = op(t, [(leg.start, 0), (leg.start + 0.16, 0.86), (leg.end - 0.17, 0.77), (leg.end, 0)])
    shape = "M" + "L".join(f(p) for p in points)
    stroke = f'pathLength="1" stroke-dasharray="{span:.6f} 2" stroke-linecap="round" stroke-linejoin="round"'
    return group(
        line(shape, "#57e5bf", 5.7, 0.13, wave, stroke) + line(shape, "#afffd9", 1.8, 0.59, wave, stroke),
        'opacity="0"',
        alpha,
    )


def render(tour, night):
    """一次只出现一把剑。换畦发生在两次出入画之间，遮蔽跨行的平移。"""
    if not tour.passes:
        return ""
    frames = [frame for part in tour.passes for frame in part.frames]
    t = tour.period
    move = a("translate", t, [(s, (x, y)) for s, x, y, r, k in frames])
    turn = a("rotate", t, [(s, r) for s, x, y, r, k in frames])
    scale = a("scale", t, [(s, k) for s, x, y, r, k in frames])
    visible = []
    for part in tour.passes:
        visible.extend([(part.start, 0), (part.start + 0.14, 1), (part.end - 0.17, 1), (part.end, 0)])
    body = group(group(blade(night), "", scale), "", turn)
    trail = "".join(wake(part, t) for part in tour.passes)
    return trail + group(body, 'data-scene="bamboo-sword" opacity="0"', move + op(t, visible))
