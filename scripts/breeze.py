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

SEASON = 26
YEAR = 2 * SEASON
CONTACT = 5.38
LANDING = (973, 792)
NEEDLE = (1037, 173)


def gradients(night):
    steam = "#acf5ff" if night else "#fff9e7"
    return (
        grad("gold", [(0, "#fff6b9", 1), (0.28, "#ffcf67", 0.65), (1, "#ff8b19", 0)], radial=True)
        + grad(
            "jade",
            [(0, "#ecffcc", 1), (0.19, "#abffda", 0.93), (0.49, "#3ef9b0", 0.39), (1, "#1ee8b4", 0)],
            radial=True,
        )
        + grad("mist", [(0, steam, 0), (0.45, steam, 0.98), (0.64, steam, 0.67), (1, steam, 0)], False)
    )


def air(night):
    """瀑布分段落水，沿原河道行进。灯、岚、萤火彼此错相。"""
    spark = "#cdfff7" if night else "#fff6db"
    out = glow(1699, 408, 60 if night else 38, "gold", 0.81, 4.32)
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


def arrival(x, y, pond, speed):
    return CONTACT + hypot(x - pond[0], y - pond[1]) / speed


def field_wave(x, y, speed, night):
    """两畦共用画布上的一个波心，波前与各株展叶使用同一个距离函数。"""
    tint = "#91fad5" if night else "#c6ffad"
    out = ""
    for delay, width, alpha in [(0, 32, 0.101), (0, 2.1, 0.36), (0.17, 1.2, 0.18)]:
        start = CONTACT + delay
        grow = a("r", SEASON, [(start, 0), (start + 4, 4 * speed)])
        luminance = op(
            SEASON, [(start, 0), (start + 0.26, alpha), (start + 1.8, alpha * 0.73), (start + 3.8, 0)]
        )
        out += dot(x, y, 0, "none", 0, grow + luminance, f'stroke="{tint}" stroke-width="{width}"')
    return group(out, 'class="event"')


def dew(night):
    """松下凝露。自月边引光，越过左侧崖口，落进画卷和药圃的交界。"""
    t = SEASON
    x, y = LANDING
    out = ""
    strands = [
        "M947 330C1003 388 1142 291 1246 349S1353 469 1412 470",
        "M962 338C1034 486 1197 343 1292 426S1383 496 1412 470",
    ]
    for i, d in enumerate(strands):
        start = 0.57 + i * 0.52
        motion = a("stroke-dashoffset", t, [(start, 1), (start + 2.24, -0.24)], "ease")
        fade = op(t, [(start, 0), (start + 0.35, 0.77), (start + 1.75, 0.98), (start + 2.24, 0)])
        for fraction, ink, w in [(0.18, "#b0ffe5" if night else "#579176", 2.6), (0.014, "#ffffcd", 6)]:
            out += line(
                d,
                ink,
                w,
                0,
                motion + fade,
                f'pathLength="1" stroke-dasharray="{fraction} 1.6" stroke-linecap="round"',
            )
    for i, (sx, sy) in enumerate(
        [(1345, 416), (1266, 584), (1478, 590), (1558, 498), (1436, 638), (1524, 348)]
    ):
        st = 1.28 + i * 0.172
        anim = flypath(
            t,
            [
                (st, sx, sy),
                (st + 0.92, (sx + 1412) * 0.5 + 13, (sy + 470) * 0.5 - 33),
                (st + 1.39, 1412, 471),
            ],
        )
        fade = op(t, [(st, 0), (st + 0.32, 1), (st + 1.3, 1), (st + 1.42, 0)])
        out += group(dot(0, 0, 14, "url(#jade)") + rect(-2, -2, 5, 5, "#fffcca"), 'opacity="0"', anim + fade)
    out += dot(
        1412,
        475,
        93,
        "url(#jade)",
        0,
        op(t, [(1, 0), (2.8, 0.57), (3.44, 0.99), (3.98, 0.59), (4.45, 0)], mode="ease"),
    )
    out += star(1412, 459, 37, "#f4ffc0", 0, op(t, [(2.8, 0), (3.43, 1), (3.89, 0.31), (4.17, 0)]))
    # 液滴先上浮，越过崖口后按抛物线加速。尾迹只在离瓶后出现。
    pts = [(2.93, 1412, 462), (3.49, 1412, 436), (3.83, 1379, 408), (4.12, 1301, 394)]
    for i in range(1, 13):
        u = i / 12
        pts.append((4.12 + (CONTACT - 4.12) * u, 1301 - 369 * u + 41 * u * u, 394 + (y - 394) * u * u))
    for i in range(5, 0, -1):
        delay = 0.023 * i
        trail = a("translate", t, [(q + delay, (xx, yy)) for q, xx, yy in pts])
        alpha = op(t, [(3.71, 0), (4.26, (6 - i) * 0.137), (CONTACT, (6 - i) * 0.128), (CONTACT + delay, 0)])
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
            (2.93, 0.08),
            (3.68, 0.88),
            (4.12, 1.17),
            (4.55, 1),
            (5.29, (0.86, 1.29)),
            (CONTACT, (1.35, 0.55)),
            (CONTACT + 0.05, 0.1),
        ],
    )
    spin = a("rotate", t, [(2.93, 180), (3.71, 125), (4.12, 90), (4.68, 43), (5.33, 19), (CONTACT, 3)])
    out += group(
        group(group(drop, "", shape), "", spin),
        'opacity="0"',
        a("translate", t, [(q, (xx, yy)) for q, xx, yy in pts])
        + op(t, [(2.93, 0), (3.23, 1), (CONTACT, 1), (CONTACT + 0.05, 0)]),
    )
    out += beads(night, 19, t, CONTACT, x, y)
    out += ellipse(
        x,
        y,
        207,
        54,
        "url(#jade)",
        'opacity="0"',
        op(t, [(CONTACT - 0.13, 0), (CONTACT + 0.08, 0.94), (CONTACT + 0.43, 0.34), (CONTACT + 1.43, 0)]),
    )
    out += ripples(x, y, 260, 26, t, [CONTACT, CONTACT + 0.17, CONTACT + 0.43], "#b7ffd8", 0.97, 1.87, 2.6)
    return group(out, 'data-scene="dew"')


def messenger(latest, compact, w, horizon, sx, sy, left):
    """最新一株的萤光从空白边缘飞起，穿过溪水，停在松针上。"""
    x, y, day = latest
    nx, ny = NEEDLE
    tx, ty = (nx - left) * sx, ny * sy
    edge = w - (17 if compact else 21)
    pts = [
        (8.93, x, y),
        (9.21, x - 1, y - 13),
        (9.61, (x + edge) * 0.5, y - 18),
        (9.93, edge, y - 34),
        (10.46, edge, horizon - 35),
        (10.94, (1691 - left) * sx, 544 * sy),
        (11.36, (1553 - left) * sx, 339 * sy),
        (11.88, (1280 - left) * sx, 226 * sy),
        (12.39, tx, ty),
    ]
    # 老账号在一年内只有较早的记录时，沿原来的格位升空。
    if x < w * 0.69:
        pts[2:5] = [(9.72, x + 8, y - 28), (10.16, x - 11, (horizon + y) / 2), (10.64, x, horizon - 45)]
        pts[5] = (10.94, (x + tx) * 0.5, 590 * sy)
        pts[6] = (11.36, tx - 53, 431 * sy)
        pts[7] = (11.94, tx - 26, 248 * sy)
    corners = "M-11 -5V-11H-5M5 -11H11V-5M11 5V11H5M-5 11H-11V5"
    focus = op(YEAR, [(8.3, 0), (8.64, 0.99), (11.92, 0.97), (12.4, 0)])
    close = a("scale", YEAR, [(8.3, 1.61), (8.69, 0.95), (8.91, 1.09), (9.17, 1), (12, 1), (12.4, 1.28)])
    flash = at(x, y, group(line(corners, "#ffe2a0", 2.35), 'opacity="0"', focus + close))
    flash += star(x, y, 13, "#fffaca", 0, op(YEAR, [(8.66, 0), (8.93, 1), (9.25, 0)]))
    body = dot(0, 0, 17, "url(#gold)") + star(0, 0, 7, "#fffcd3") + rect(-2, -2, 4, 4, "#fffed7")
    wings = path("M-1 0Q-13 -10 -10 -3Q-9 1 -1 0M1 0Q13 -10 10 -3Q9 1 1 0", "#fffab5")
    body += group(wings, "", cycle("scale", 0.24, [(1, 0.3), (0.86, 1.2), (1, 0.3)]))
    flash += group(
        body, 'opacity="0"', flypath(YEAR, pts) + op(YEAR, [(8.8, 0), (9.02, 1), (12.32, 1), (12.56, 0)])
    )
    return group(flash, f'data-messenger="{day.stamp}"')
