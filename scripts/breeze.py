"""松间风物。以原画的像素坐标作画，灵草园的水波使用页面坐标。"""

from math import hypot
from random import Random

from brush import (
    a,
    at,
    beads,
    cycle,
    dot,
    ellipse,
    flow,
    flypath,
    glow,
    grad,
    group,
    line,
    mist,
    op,
    path,
    rect,
    ripples,
    star,
)

LANDING = (973, 792)


def gradients(theme):
    steam = {"dawn": "#fff9e7", "day": "#eaffff", "dusk": "#ffc5a3", "night": "#acf5ff"}[theme]
    return (
        grad("gold", [(0, "#fff6b9", 1), (0.28, "#ffcf67", 0.65), (1, "#ff8b19", 0)], radial=True)
        + grad(
            "jade",
            [(0, "#ecffcc", 1), (0.19, "#abffda", 0.93), (0.49, "#3ef9b0", 0.39), (1, "#1ee8b4", 0)],
            radial=True,
        )
        + grad("mist", [(0, steam, 0), (0.45, steam, 0.98), (0.64, steam, 0.67), (1, steam, 0)], False)
    )


def air(theme):
    """瀑布分段落水，沿原河道行进。灯、岚、萤火彼此错相。"""
    night = theme == "night"
    spark = {"dawn": "#fff6db", "day": "#f1ffff", "dusk": "#ffcb87", "night": "#cdfff7"}[theme]
    out = ""
    if theme != "day":
        out += glow(1699, 408, 60 if night else 38, "gold", 0.81, 4.32)
        out += glow(1824, 402, 49, "gold", 0.43, 6.14, 1.75)
    out += glow(1412, 477, 37, "jade", 0.79, 3.77)
    falls = [
        ("M1102 407Q1078 409 1075 424L1070 533", 3.2, 73, 0.98),
        ("M1075 418L1078 538", 4.6, 94, 1.03),
        ("M1086 421L1084 541", 3.2, 91, 1.14),
        ("M1089 534L1068 556 1060 599", 3.1, 50, 0.71),
        ("M1768 570Q1757 584 1742 583L1724 588 1719 613", 4, 42, 0.69),
        ("M1745 583L1733 588 1733 612 1701 615 1694 641", 3.7, 54, 0.93),
        ("M1740 610L1710 620 1705 644 1645 652", 3.6, 49, 0.83),
        ("M1614 649L1689 655 1715 668 1673 675 1747 695 1741 708 1794 725", 3.2, 68, 2.02),
        ("M1790 724v81m14-77v73m15-73v58", 4.4, 63, 0.71),
        ("M543 598Q571 593 621 589M554 602Q734 621 570 639T673 682", 3.2, 78, 3.2),
        ("M590 600Q723 620 563 643T610 666", 2, 62, 2.54),
    ]
    for i, (d, w, length, seconds) in enumerate(falls):
        out += flow(d, w, length, seconds, 0.64 if night else 0.78, 0.31 * i, spark)
    for i, (x, y, w, h) in enumerate(
        [
            (1080, 541, 56, 25),
            (1060, 606, 88, 26),
            (826, 563, 174, 37),
            (596, 510, 176, 34),
            (390, 554, 180, 43),
            (745, 686, 207, 41),
            (1109, 646, 193, 41),
            (1651, 651, 39, 10),
            (535, 447, 220, 24),
            (927, 385, 119, 15),
        ]
    ):
        out += mist(x, y, w, h, night, 2 + 3 * i)
    # 远处的日光在水面闪，近处是几簇固定在原草叶附近的萤火。
    rng = Random(404)
    for x, y in [
        (569, 598),
        (618, 612),
        (630, 630),
        (557, 648),
        (590, 663),
        (1665, 653),
        (1715, 670),
        (1720, 682),
        (1761, 712),
        (1782, 722),
    ]:
        phase, period = rng.random() * 3, 2.3 + rng.random() * 2.5
        out += rect(
            x,
            y,
            rng.randint(9, 28),
            2.5,
            spark,
            'opacity=".5"',
            cycle("opacity", period, [0.03, 0.96, 0.03], phase)
            + cycle("translate", period, [(-8, 0), (7, 0), (-8, 0)], phase),
        )
    if theme == "day":
        return out
    for i, (x, y) in enumerate(
        [
            (1560, 628),
            (1611, 555),
            (1647, 503),
            (1520, 736),
            (1548, 713),
            (1250, 633),
            (1178, 615),
            (1866, 548),
            (1785, 485),
            (434, 657),
            (399, 604),
            (1304, 691),
            (586, 706),
            (913, 669),
            (375, 624),
        ]
    ):
        period = rng.uniform(5, 10)
        drift = rng.uniform(-23, 31)
        phase = rng.uniform(0, period)
        color = ("#ffe8a2", "#d6ffcf", "#a1fefd")[i % 3] if night else "#fff1a4"
        spirit = dot(0, 0, 10, "url(#gold)", 0.38) + rect(-2, -2, 5, 5, color)
        out += at(
            x,
            y,
            group(
                spirit,
                'opacity=".5"',
                cycle("opacity", period, [0.03, 0.8, 0.19, 0.95, 0.03], phase)
                + cycle("translate", period, [(0, 0), (drift, -27), (-12, -38), (-8, -13), (0, 0)], phase),
            ),
        )
    if night:
        for i, (x, y) in enumerate(
            [
                (765, 43),
                (827, 68),
                (902, 41),
                (775, 178),
                (673, 230),
                (1066, 30),
                (142, 54),
                (455, 59),
                (1204, 224),
                (1000, 111),
            ]
        ):
            out += star(
                x,
                y,
                4 + (i % 3) * 2,
                "#e1fff7",
                0,
                cycle("opacity", 4 + i * 0.46, [0.08, 0.09, 0.89, 0.17, 0.08], i * 1.3),
            )
    return out


def arrival(x, y, pond, speed, tour):
    return tour.contact + hypot(x - pond[0], y - pond[1]) / speed


def field_wave(x, y, speed, night, tour):
    """两畦共用画布上的一个波心，波前与各株展叶使用同一个距离函数。"""
    tint = "#91fad5" if night else "#c6ffad"
    out = ""
    for delay, width, alpha in [(0, 32, 0.101), (0, 2.1, 0.39), (0.17, 1.2, 0.2)]:
        start = tour.contact + delay
        grow = a("r", tour.period, [(start, 0), (start + 4, 4 * speed)])
        luminance = op(
            tour.period, [(start, 0), (start + 0.26, alpha), (start + 1.8, alpha * 0.73), (start + 3.8, 0)]
        )
        out += dot(x, y, 0, "none", 0, grow + luminance, f'stroke="{tint}" stroke-width="{width}"')
    return group(out, 'class="event" data-scene="wave"')


def dew(night, tour):
    """剑过之后，瓶口只凝一滴。出瓶时短暂悬浮，绕过崖缘，再向池心加速。"""
    t, start, impact = tour.period, tour.rest, tour.contact
    x, y = LANDING
    out = ""
    for i, (sx, sy) in enumerate(
        [(1345, 416), (1266, 584), (1478, 590), (1558, 498), (1436, 638), (1524, 348)]
    ):
        st = start + 0.045 * i
        anim = flypath(
            t,
            [
                (st, sx, sy),
                (st + 0.45, (sx + 1412) * 0.5 + 13, (sy + 470) * 0.5 - 33),
                (st + 0.76, 1412, 471),
            ],
        )
        fade = op(t, [(st, 0), (st + 0.18, 1), (st + 0.63, 1), (st + 0.77, 0)])
        out += group(dot(0, 0, 14, "url(#jade)") + rect(-2, -2, 5, 5, "#fffcca"), 'opacity="0"', anim + fade)
    out += dot(
        1412,
        475,
        93,
        "url(#jade)",
        0,
        op(
            t,
            [(start, 0), (start + 0.6, 0.65), (start + 0.95, 0.99), (start + 1.32, 0.39), (start + 1.6, 0)],
            mode="ease",
        ),
    )
    out += star(
        1412,
        459,
        37,
        "#f4ffc0",
        0,
        op(t, [(start + 0.43, 0), (start + 0.91, 1), (start + 1.12, 0.31), (start + 1.34, 0)]),
    )
    lift = start + 1.36
    pts = [(start + 0.63, 1412, 462), (start + 0.94, 1412, 436), (start + 1.15, 1379, 408), (lift, 1301, 394)]
    for i in range(1, 17):
        u = i / 16
        pts.append((lift + (impact - lift) * u, 1301 - 369 * u + 41 * u * u, 394 + (y - 394) * u * u))
    for i in range(5, 0, -1):
        delay = 0.012 * i
        trail = a("translate", t, [(q + delay, (xx, yy)) for q, xx, yy in pts])
        alpha = op(
            t, [(start + 1, 0), (lift, (6 - i) * 0.137), (impact, (6 - i) * 0.128), (impact + delay, 0)]
        )
        out += group(dot(0, 0, 11 - i * 1.45, "#baffcf"), 'opacity="0"', trail + alpha)
    drop = dot(0, 0, 55, "url(#jade)", 0.86)
    drop += path(
        "M0 -23Q-3 -13 -12 -4C-24 19 20 24 14 -2Q9 -11 0 -23Z",
        "#4ce1aa",
        'stroke="#144f46" stroke-width="2.4"',
    )
    drop += path("M-12 2Q-2 9 12 -2Q15 12 2 14Q-8 15 -12 2Z", "#008676")
    drop += ellipse(-5, -1, 5, 7, "#fffedb") + dot(5, 9, 3, "#baff9f")
    shape = a(
        "scale",
        t,
        [
            (start + 0.63, (0.08, 0.08)),
            (start + 1.08, (0.91, 0.91)),
            (lift, (1.23, 1.23)),
            (lift + 0.31, (1.1, 1.1)),
            (impact - 0.06, (0.92, 1.38)),
            (impact, (1.35, 0.55)),
            (impact + 0.05, (0.1, 0.1)),
        ],
    )
    spin = a(
        "rotate",
        t,
        [
            (start + 0.63, 180),
            (start + 1.1, 125),
            (lift, 90),
            (lift + 0.42, 43),
            (impact - 0.04, 19),
            (impact, 3),
        ],
    )
    out += group(
        group(group(drop, "", shape), "", spin),
        'opacity="0" data-droplet="1"',
        a("translate", t, [(q, (xx, yy)) for q, xx, yy in pts])
        + op(t, [(start + 0.63, 0), (start + 0.87, 1), (impact, 1), (impact + 0.05, 0)]),
    )
    out += beads(night, 19, t, impact, x, y)
    out += ellipse(
        x,
        y,
        207,
        54,
        "url(#jade)",
        'opacity="0"',
        op(t, [(impact - 0.09, 0), (impact + 0.08, 0.94), (impact + 0.43, 0.34), (impact + 1.43, 0)]),
    )
    out += ripples(x, y, 260, 26, t, [impact, impact + 0.17, impact + 0.43], "#b7ffd8", 0.97, 1.87, 2.6)
    return group(out, 'data-scene="dew"')


def highlight(latest, tour):
    """药田复原后，短暂标出最后一个有贡献的日期。"""
    x, y, day = latest
    s, t = tour.focus, tour.period
    corners = "M-11 -5V-11H-5M5 -11H11V-5M11 5V11H5M-5 11H-11V5"
    focus = op(t, [(s, 0), (s + 0.34, 0.98), (s + 2.35, 0.97), (s + 2.78, 0)])
    close = a(
        "scale",
        t,
        [(s, 1.45), (s + 0.35, 0.95), (s + 0.55, 1.06), (s + 0.83, 1), (s + 2.4, 1), (s + 2.78, 1.2)],
    )
    return at(
        x,
        y,
        group(line(corners, "#ffe2a0", 2.35), 'opacity="0"', focus + close),
        attr=f'data-latest="{day.stamp}"',
    )
