"""七十二日，青锋化鹤。每一天都沿自己的轨迹从松梢飞往翼面。
只用 SVG 几何和时间轴。画框、人物、镜头在全程保持不动。
"""

from functools import lru_cache
from math import atan2, cos, degrees, hypot, pi, sin
from random import Random

from breeze import NEEDLE
from breeze import YEAR as T
from brush import (
    a,
    at,
    cycle,
    dot,
    flypath,
    grad,
    group,
    line,
    op,
    path,
    points,
    star,
)

ROUND = 14.96
UNFOLD = 15.91
OPEN = 16.65
FOLD = 20.57
END = 22.98
TEMPLE = (1109, 328)
BUNCHES = (
    (1035, 160),
    (1110, 180),
    (1193, 129),
    (1233, 95),
    (1182, 60),
    (1121, 79),
    (1356, 39),
    (1412, 31),
    (1477, 194),
    (1533, 130),
    (1570, 224),
    (1540, 181),
)
# 主羽 22，覆羽 14。两翼总计 72。日期交错落在不同羽列，避免一排金色挤在一起。
PRIMARIES = 22


def mix(x, y, s):
    return x + (y - x) * s


def between(p, q, s):
    return mix(p[0], q[0], s), mix(p[1], q[1], s)


def bezier(x, y, z, w, t):
    p, q, r = between(x, y, t), between(y, z, t), between(z, w, t)
    return between(between(p, q, t), between(q, r, t), t)


def unit(u):
    return max(0, min(1, u))


def smooth(u):
    u = unit(u)
    return u * u * (3 - 2 * u)


def definitions(night):
    """一把剑的剑脊也是一片羽毛的羽轴，在展开时变成淡金和月白。"""
    defs = grad(
        "plume", [(0, "#468d8e", 1), (0.25, "#82c4bd", 1), (0.64, "#eaffea", 1), (1, "#fffef1", 1)], False
    )
    defs += grad(
        "quill", [(0, "#377d83", 1), (0.48, "#214958", 1), (0.83, "#0e2d44", 1), (1, "#12485b", 1)], False
    )
    defs += grad("breast", [(0, "#ffffef", 1), (0.53, "#ddf9e6", 1), (1, "#5caaa6", 1)])
    defs += grad("shade", [(0, "#102735", 0), (0.48, "#053045", 0.7), (1, "#0c2336", 0)], radial=True)
    for warm in [0, 1]:
        tint = ("#ffc758" if warm else "#a4ffea") if night else ("#ffc354" if warm else "#a5f2d6")
        name = ("cold", "warm")[warm]
        metal = path(
            "M-21 -2H-4L-1 -8L3 -7L6 -3H85L100 0L85 3H6L3 7L-1 8L-4 2H-21Z",
            tint,
            'stroke="#154c53" stroke-width="1.7"',
        )
        metal += path("M5 -2H85L99 0H5Z", "#fffdec")
        metal += path("M-23 -3H-18V3H-23ZM-3 -9L4 -7L2 -4V4L4 7L-3 9V5L-1 4V-4L-3 -5Z", "#ffeec5")
        if warm:
            metal += dot(-15, 0, 28, "url(#gold)", 0.88)
            metal += path("M-18 -1L-23 -2Q-33 4 -44 0Q-35 8 -22 2L-18 1Z", "#ffac49")
        defs += f'<g id="sword-{name}">{metal}</g>'
        for k, style in enumerate(("quill", "plume", "cover")):
            # 羽片在根部叠压，末端露出分叉。金穗在展翅时移到相应羽尖。
            col = ("url(#quill)", "url(#plume)", "url(#breast)")[k]
            outline = ("#55b9b7", "#4f9d99", "#58a5a0")[k]
            contour = "M-10 -1Q-4 -12 28 -11Q73 -10 101 -2Q92 4 73 5L80 3Q62 11 24 11Q-9 13 -10 -1Z"
            if style == "cover":
                contour = "M-12 0Q0 -15 39 -13Q86 -9 99 0Q89 12 29 13Q-7 13 -12 0Z"
            feather = path(contour, col, f'stroke="{outline}" stroke-width=".85"')
            shaft = "#ffcc67" if warm else ("#9ee7db" if k == 0 else "#ffffed")
            feather += path("M-4 0Q30 -4 98 -2Q26 -1 -4 1Z", shaft)
            if warm:
                feather += path(
                    "M55 -3Q85 -6 101 -2Q94 4 76 4L79 2L65 4L74 0Z",
                    "#fbbb53",
                    'stroke="#ffeca6" stroke-width="1"',
                )
            elif k == 0:
                feather += path("M68 -4L101 -2L87 2Z", "#99ded2")
            defs += f'<g id="{style}-{name}">{feather}</g>'
    return defs


def phase(t):
    # 发力、滑翔、再发力。两次振翅之间没有停帧。
    return (t - 16.80) * pi * 1.06 + 0.32 * sin((t - 16.8) * pi * 1.06)


@lru_cache(maxsize=512)
def pose(t):
    # 掠向左岸时先下沉再抬起，躯干的上下起伏滞后于肩关节。
    u = (t - OPEN) / (FOLD - OPEN)
    x = 1064 - 478 * u - 29 * sin(pi * u)
    y = 503 + 68 * sin(pi * u) - 14 * sin(2 * pi * u) + 12 * sin(phase(t) - 0.7)
    size = 0.815 + 0.205 * sin(pi * u) - 0.103 * u
    tilt = 0.096 * cos(pi * u) - 0.052 + 0.033 * sin(phase(t) + 0.7)
    return x, y, size, tilt


def plane(t, p):
    x, y, k, angle = pose(t)
    dx, dy = p
    return x + k * (dx * cos(angle) - dy * sin(angle)), y + k * (dy * cos(angle) + dx * sin(angle))


# 近、远翼的腕、肘、肩和扇缘有不同的透视与迎角。
# 每组坐标包括上举和下压两个姿态。弯曲来自相邻关节的相位差。
WINGS = {
    1: (
        ((27, -167), (-7, -76), (-30, -31), (69, -8)),
        ((-4, 102), (-34, 65), (-28, 14), (67, 9)),
        ((132, -237), (263, -212), (213, -71), (111, 0)),
        ((124, 199), (214, 196), (176, 64), (102, 19)),
    ),
    -1: (
        ((-106, -150), (-72, -97), (-61, -46), (46, -19)),
        ((-126, 52), (-109, 44), (-62, 11), (52, -3)),
        ((-150, -192), (-59, -204), (-6, -105), (90, -15)),
        ((-158, 140), (-59, 155), (5, 80), (96, 12)),
    ),
}


def pinion(t, side, i):
    """不同的肩、腕、羽尖滞后。所有羽轴都沿根尖方向转动。"""
    high, low, edge0, edge1 = WINGS[side]
    cover = i >= PRIMARIES
    u = (i - PRIMARIES) / (35 - PRIMARIES) if cover else i / (PRIMARIES - 1)
    p = phase(t) + (0.29 if side < 0 else 0)
    wrist = 0.5 - 0.5 * cos(p - 0.36 * (1 - u))
    tip = 0.5 - 0.5 * cos(p - 0.89 + 0.34 * u)
    root = between(bezier(*high, u), bezier(*low, u), wrist)
    # 上举时收腕，下一次下压时展开，避免翅膀在过中线的瞬间变成直线。
    outer = between(bezier(*edge0, u), bezier(*edge1, u), tip)
    outer = (
        outer[0] + (31 if side > 0 else -17) * sin(p - 0.39) * (1 - u),
        outer[1] - 14 * sin(u * pi) * sin(p),
    )
    start = between((-28, -12), (63, 1), u)
    if cover:
        end = between(root, outer, 0.37 - 0.1 * u + 0.039 * sin(10 * u))
        root = between(start, root, 0.07 + 0.12 * u)
        outer = end
    else:
        root = between(start, root, 0.79)
    return plane(t, root), plane(t, outer)


def anatomy():
    """丹顶、长颈、肩胛、两条向后伸展的腿与尾羽，分层随躯干运动。"""
    outline = 'stroke="#204956" stroke-width="1.45" stroke-linejoin="round"'
    legs = ""
    for k in range(2):
        n = -1 if k == 0 else 1
        d = f"M69 12 Q93 {18 + n * 6} 133 {19 + n * 5} L243 {23 + n * 10} L274 {25 + n * 10}"
        foot = line(d, "#0b3245", 5.7) + line(d, "#96d7c8", 1.9)
        foot += line(f"M246 {23 + n * 10}l25 -5m-21 5l20 6", "#d3f7db", 1.8)
        legs += at(
            92, 13, group(at(-92, -13, foot), "", cycle("rotate", 1.89, [0, n * 3.5, -n * 1.6, 0], k * 0.13))
        )
    tail = path(
        "M25 -25Q102 -25 145 -6L121 -3L163 5Q145 12 112 6L147 15Q126 18 95 12L118 22Q81 26 55 17Z",
        "#163d4d",
        'stroke="#8ed5c2" stroke-width="1.6"',
    )
    tail += path("M23 -25Q94 -25 149 -8Q125 -2 97 -10L120 0Q93 4 53 -3Z", "#e2fce6")
    neck = path(
        "M-41 -31C-91 -32 -130 -42 -184 -65L-222 -78Q-239 -83 -252 -71L-240 -60"
        "Q-205 -61 -166 -38Q-104 -3 -76 12Q-48 35 -9 29L44 12L6 -21Z",
        "url(#breast)",
        outline,
    )
    neck += path(
        "M-250 -69Q-233 -79 -215 -70C-156 -50 -128 -16 -65 -6L-82 6C-147 -20 -189 -62 -225 -61L-242 -61Z",
        "#10323c",
    )
    neck += line("M-218 -76Q-173 -62 -151 -49T-79 -29", "#fffef2", 4)
    # 丹顶一抹朱砂。喙与眼在小屏幕仍能读出方向。
    neck += path("M-247 -72L-316 -80L-249 -62L-232 -66Z", "#ffd48b", outline)
    neck += line("M-309 -79L-248 -67", "#6e5941", 1.4)
    neck += path(
        "M-254 -72C-247 -87 -227 -89 -211 -73L-204 -66L-229 -72Z",
        "#ff5c3f",
        'stroke="#ffe2aa" stroke-width="2"',
    )
    neck += dot(-239, -70, 4.5, "#fff9be") + dot(-240, -70, 2.6, "#102f3a")
    torso = path(
        "M-94 -32C-57 -53 47 -35 112 -9L99 0L128 5Q90 11 53 10"
        "C28 26 -24 49 -83 10Q-107 -4 -133 -20Q-104 -8 -70 -9Z",
        "url(#breast)",
    )
    torso += path("M-81 10Q-20 34 42 13Q-25 43 -66 21Z", "#5ba6a2")
    torso += path("M-54 -24Q-7 -43 80 -17Q20 -25 -26 -10Z", "#fbfff1")
    return legs + tail + neck + torso


def mounted(content, frames):
    def anim(name, fn):
        return a(name, T, [(t, fn(*pose(t))) for t in frames])

    tilt = anim("rotate", lambda x, y, k, b: degrees(b))
    zoom = anim("scale", lambda x, y, k, b: k)
    pos = anim("translate", lambda x, y, k, b: (x, y))
    fade = op(T, [(16.19, 0), (16.61, 1), (20.47, 1), (20.89, 0)])
    return group(group(group(content, "", zoom), "", tilt), 'opacity="0"', pos + fade)


def mantle(side, frames):
    """穿在飞羽下的翼膜，由真正的肘腕坐标张成。"""
    shapes = []
    for t in frames:
        axis = [pinion(t, side, i) for i in range(PRIMARIES)]
        tips = [between(root, tip, 0.58) for root, tip in axis[::3]]
        palm = [plane(t, (-58, -7)), axis[6][0], axis[0][0]] + tips + [plane(t, (68, 4))]
        shapes.append((t, points(palm) + "Z"))
    fade = op(T, [(16.36, 0), (OPEN, 1), (FOLD, 1), (20.81, 0)])
    return path(shapes[0][1], "url(#breast)", 'opacity="0"', a("d", T, shapes) + fade)


def ring(i, t):
    tier = 0 if i < 36 else (1 if i < 60 else 2)
    k = i - (0, 36, 60)[tier]
    p = 2 * pi * k / (36, 24, 12)[tier] + tier * 0.22
    p += (t - 15.43) * (0.79 + 0.21 * tier) * (-1 if tier == 1 else 1)
    r = (214, 143, 75)[tier] * (1 + 0.052 * cos(6 * p) + 0.054 * cos(4 * (t - 15.48)))
    dx, dy = r * cos(p), r * sin(p)
    x, y = 950 + dx + 0.12 * dy, 481 + dy * 0.44 - dx * 0.12
    return (x, y), degrees(atan2(y - 481, x - 950))


def blade_frames(i, side, k, poses):
    """采样一条连续的飞行路线，从松针到剑阵再到翼羽，最终越过云谷归山。"""
    rng = Random(i + 404)
    bx, by = BUNCHES[(i * 7 + 1) % len(BUNCHES)]
    branch = (bx + rng.uniform(-31, 29), by + rng.uniform(-15, 12))
    begin = 13.57 + i * 0.0065 + rng.uniform(0, 0.17)
    if i == 0:
        branch = (1003, 387)
        begin = 13.41
    frames = []

    def put(t, p, angle, sx, sy):
        if frames:
            last = frames[-1][2]
            angle = last + (angle - last + 180) % 360 - 180
        frames.append((t, p, angle, (sx, sy)))

    goal, direction = ring(i, ROUND)
    orbit = ring(i, ROUND + 0.08)[0]
    c1 = (max(946, branch[0] - rng.uniform(20, 305)), branch[1] + rng.uniform(90, 270))
    c2 = (goal[0] - (orbit[0] - goal[0]) * 4, goal[1] - (orbit[1] - goal[1]) * 4)
    weight = rng.uniform(0.31, 0.39)
    for n in range(11):
        u = n / 11
        center = bezier(branch, c1, c2, goal, u)
        nx, ny = bezier(branch, c1, c2, goal, u + 0.002)
        tangent = degrees(atan2(ny - center[1], nx - center[0]))
        turn = smooth((u - 0.47) / 0.53)
        angle = tangent + turn * ((direction - tangent + 180) % 360 - 180)
        put(mix(begin, ROUND, u), center, angle, weight * (0.11 + 0.89 * smooth(u / 0.5)), 0.81)
    for n in range(11):
        t = mix(ROUND, UNFOLD, n / 10)
        center, angle = ring(i, t)
        put(t, center, angle, weight, 0.83)

    # 从环面飞向翼面，根、尖与开合尺度分开计算。
    def feather(t):
        r, p = pinion(t, side, k)
        dx, dy = p[0] - r[0], p[1] - r[1]
        wide = 1.37 if k < PRIMARIES else 1.11
        if side < 0:
            wide *= 0.89
        return r, degrees(atan2(dy, dx)), max(0.13, hypot(dx, dy) * 0.01), wide * pose(t)[2]

    root, target, l, b = feather(OPEN)
    prev = ring(i, UNFOLD - 0.08)[0]
    cp = (center[0] + (center[0] - prev[0]) * 3, center[1] + (center[1] - prev[1]) * 3)
    before = between(root, feather(OPEN + 0.08)[0], -2.4)
    for j in range(1, 10):
        u = j / 10
        r = bezier(center, cp, before, root, u)
        alpha = smooth(u)
        put(
            mix(UNFOLD, OPEN, u),
            r,
            angle + alpha * ((target - angle + 180) % 360 - 180),
            mix(weight, l, smooth((u - 0.39) / 0.61)),
            mix(0.83, b, alpha),
        )
    for t in poses:
        put(t, *feather(t))
    # 从翼梢逐次化为剑光，以同一座峰顶作为远处消失点。
    r, angle, l, b = feather(FOLD)
    v = between(r, feather(FOLD - 0.08)[0], -1.8)
    start = FOLD + 0.41 + 0.41 * (i / 72) + rng.uniform(0, 0.19)
    stream = (430 + rng.uniform(-66, 111), 515 + rng.uniform(-85, 71))
    lead = (stream[0] + rng.uniform(49, 81), stream[1] + rng.uniform(6, 37))
    for n in range(1, 8):
        u = n / 8
        put(
            mix(FOLD, start, u),
            bezier(r, v, stream, lead, u),
            mix(angle, 370 if angle > 180 else 10, smooth(u)),
            mix(l, 0.53, smooth(u * 1.6)),
            mix(b, 0.72, u),
        )
    dest = (TEMPLE[0] + rng.uniform(-14, 14), TEMPLE[1] + rng.uniform(-6, 9))
    c1 = (724 + rng.uniform(-100, 70), lead[1] + rng.uniform(-9, 44))
    c2 = (854 + rng.uniform(-96, 83), 363 + rng.uniform(-26, 88))
    end = mix(22.12, END, (start - FOLD - 0.41) / 0.60)
    for n in range(13):
        u = n / 12
        center = bezier(lead, c1, c2, dest, u)
        dx, dy = bezier(lead, c1, c2, dest, u + 0.002)
        put(
            mix(start, end, u),
            center,
            degrees(atan2(dy - center[1], dx - center[0])),
            0.53 * (1 - u) ** 0.78 + 0.014,
            0.71 * (1 - u) + 0.07,
        )
    return frames


def blade(day, i, side, k, poses):
    frames = blade_frames(i, side, k, poses)
    begin, end = frames[0][0], frames[-1][0]
    src = "warm" if day.count else "cold"
    style = "cover" if k >= PRIMARIES else ("quill" if k < 14 else "plume")

    def anim(attr, column):
        return a(attr, T, [(t, v[column]) for t, *v in frames])

    # 飞剑淡去时羽纹同步长出。剑穗与金尖引用同一天的状态。
    crest = (
        f'<use xlink:href="#{style}-{src}" opacity="0">'
        + op(T, [(16.24, 0), (16.61, 1), (20.5, 1), (20.91, 0)])
        + "</use>"
    )
    flash = (
        f'<use xlink:href="#sword-{src}">'
        + op(T, [(16.24, 1), (16.62, 0), (20.57, 0), (20.93, 1)])
        + "</use>"
    )
    opacity = 1 if day.count else 0.88
    visibility = op(
        T,
        [
            (begin, 0),
            (begin + 0.17, opacity),
            (16.2, opacity),
            (16.57, 1),
            (20.72, 1),
            (21.17, 0.79),
            (end - 0.25, 0.56),
            (end, 0),
        ],
    )
    attr = f'data-blade="{day.stamp}" data-gold="{int(bool(day.count))}" opacity="0"'
    body = group(group(crest + flash, "", anim("scale", 2)), "", anim("rotate", 1))
    return group(body, attr, anim("translate", 0) + visibility)


def cue(night):
    """萤落松针，松针离枝，先有一剑。"""
    x, y = NEEDLE
    out = star(x, y, 49, "#fff3bf", 0, op(T, [(12.2, 0), (12.43, 0.98), (12.74, 0)]))
    travel = [(12.39, x, y), (12.74, 1081, 237), (13.08, 1025, 285), (13.4, 1003, 387)]
    needle = path("M0 25Q-5 0 0 -24Q6 5 0 25Z", "#86c875", 'stroke="#195b46" stroke-width="1.9"')
    twist = a("rotate", T, [(12.39, 94), (12.71, 167), (13.16, 263), (13.47, 349)])
    out += group(
        group(needle, "", twist),
        'opacity="0"',
        flypath(T, travel) + op(T, [(12.37, 0), (12.55, 1), (13.39, 1), (13.57, 0)]),
    )
    out += star(1003, 387, 57, "#fffab1", 0, op(T, [(13.33, 0), (13.51, 1), (13.86, 0)]))
    out += dot(1003, 387, 102, "url(#gold)", 0, op(T, [(13.29, 0), (13.54, 0.81), (14.02, 0)]))
    # 云层略压暗，给刃口和鹤留出对比。只影响远山，不改变镜头。
    out += at(
        903,
        500,
        dot(
            0,
            0,
            1,
            "url(#shade)",
            0,
            op(T, [(13.52, 0), (15.1, 0.38 if night else 0.32), (19.84, 0.24), (22.1, 0)]),
        ),
        (581, 232),
    )
    for i in range(3):
        start = 14.83 + i * 0.32
        pts = []
        for k in range(43):
            p = 2 * pi * k / 42
            radius = (216 - i * 70) * (1 + 0.051 * cos(6 * p))
            dx, dy = radius * cos(p), radius * sin(p)
            pts.append((950 + dx + 0.12 * dy, 481 + dy * 0.44 - dx * 0.12))
        out += line(
            points(pts),
            "#ffe79e" if i != 1 else "#c6fff3",
            1.85,
            0,
            op(T, [(start, 0), (start + 0.17, 0.74), (start + 0.3, 0.29), (16.16, 0)]),
        )
    out += star(
        950, 481, 47, "#fff5b8", 0, op(T, [(14.76, 0), (15.07, 0.76), (15.73, 0.44), (16.03, 1), (16.37, 0)])
    )
    out += dot(*TEMPLE, 68, "url(#gold)", 0, op(T, [(21.97, 0), (22.58, 0.83), (22.93, 0.5), (23.85, 0)]))
    out += star(*TEMPLE, 27, "#fffab8", 0, op(T, [(22.07, 0), (22.74, 1), (23.41, 0)]))
    return out


def flight(days, night):
    if len(days) != 72:
        raise ValueError("七十二剑需要连续七十二天的日历")
    poses = [mix(OPEN, FOLD, i / 56) for i in range(57)]
    back, front = "", ""
    for side in (-1, 1):
        feathers = ""
        for k in range(36):
            i = ((36 if side > 0 else 0) + k) * 29 % 72
            feathers += blade(days[i], i, side, k, poses)
        wing = mantle(side, poses) + feathers
        if side < 0:
            back = wing
        else:
            front = wing
    return group(cue(night) + back + mounted(anatomy(), poses) + front, 'data-scene="sword-crane"')
