"""把 GitHub 的匿名贡献日历绘成灵草园，只依赖 Python 标准库。"""

import argparse
import json
import re
import sys
from base64 import b64encode
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

import bamboo
import breeze
from brush import a, at, data_day, f, group, op, rect, star

ROOT = Path(__file__).resolve().parents[1]
TITLE = "丙等天才"
BEIJING = timezone(timedelta(hours=8))
SCENES = {"dawn": "朝霞", "day": "白昼", "dusk": "黄昏", "night": "月夜"}
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
QUERY = """query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}"""


@dataclass(frozen=True)
class Day:
    stamp: date
    count: int
    level: int


def calendar_for(login, token):
    """只查询每天的汇总，不查询仓库、提交列表或个人信息。"""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "valley-contribution-calendar",
        },
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                payload = json.load(response)
            if payload.get("errors"):
                raise RuntimeError("GitHub 返回了不完整的贡献数据")
            return payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        except (URLError, TimeoutError, RuntimeError):
            if attempt == 2:
                raise
            sleep(2 ** (attempt + 1))


def parse(calendar):
    days = [
        Day(
            date.fromisoformat(item["date"]),
            item["contributionCount"],
            LEVELS.index(item["contributionLevel"]),
        )
        for week in calendar["weeks"]
        for item in week["contributionDays"]
    ]
    if not 365 <= len(days) <= 372:
        raise ValueError("贡献日历长度异常，保留上一版")
    for index, day in enumerate(days):
        if day.stamp != days[0].stamp + timedelta(days=index):
            raise ValueError("日期重复或缺失")
        if type(day.count) is not int or day.count < 0 or bool(day.level) != bool(day.count):
            raise ValueError("贡献数与颜色等级不一致")
    if sum(day.count for day in days) != calendar["totalContributions"]:
        raise ValueError("每日贡献数之和与全年总数不符")
    return days


def arrange(days):
    first = days[0].stamp
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    cells = {divmod((d.stamp - sunday).days, 7): d for d in days}
    return cells, max(x for x, _ in cells) + 1


ART = ROOT / "assets" / "valley" / "art"
MONTHS = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]
PAL = {
    "dawn": ("#102e2c", "#163b34", "#23483e", "#7fca89", "#4bdcc0", "#ffcd57", "#ff7956"),
    "day": ("#0b3941", "#0e4142", "#205252", "#99df82", "#57e3d1", "#ffda5b", "#ff8053"),
    "dusk": ("#211f34", "#30263a", "#47354b", "#92d890", "#55dfcd", "#ffd372", "#ff7755"),
    "night": ("#051e29", "#092836", "#123747", "#7fd398", "#54dcd3", "#ffda67", "#ff7952"),
}
TYPE = """text{font-family:"Songti SC","STSong","SimSun","Noto Serif CJK SC",serif}
.small{font-family:Georgia,"Times New Roman",serif;font-variant-numeric:lining-nums}
.brush{font-family:"Kaiti SC","STKaiti","KaiTi","Songti SC","Noto Serif CJK SC",serif}
.note{font-family:"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif}"""
REDUCE = """@media(prefers-reduced-motion:reduce){.event{display:none}}"""


@lru_cache
def art(name):
    return "data:image/webp;base64," + b64encode((ART / (name + ".webp")).read_bytes()).decode()


def lettering(x, y, s, size, ink, face="", weight=500, anchor="start", spacing=0):
    return (
        f'<text x="{x}" y="{y}" class="{face}" text-anchor="{anchor}" font-size="{size}" '
        f'font-weight="{weight}" letter-spacing="{spacing}" fill="{ink}">{escape(str(s))}</text>'
    )


def inscribe(theme, compact):
    # 同一份笔迹以透明度蒙版着墨，分别适配四种天色。
    ink, accent = {
        "dawn": ("#183632", "#674f3a"),
        "day": ("#0a3040", "#205067"),
        "dusk": ("#fff0ce", "#ffcd98"),
        "night": ("#fff1cd", "#efce96"),
    }[theme]
    x, y, scale = (325, 70, 0.93) if compact else (107, 90, 1)
    return f'''<g transform="translate({x} {y}) scale({scale})">
<defs><mask id="brush" x="0" y="0" width="614" height="206" maskUnits="userSpaceOnUse" style="mask-type:alpha">
<image x="-14" y="-3" width="632" height="212" preserveAspectRatio="xMidYMid meet"
xlink:href="{art("ink")}"/>
</mask></defs>
<rect width="614" height="206" fill="{ink}" mask="url(#brush)"/>
<g transform="translate(630 85) rotate(2)">
<path fill="#b84430" d="M3 1L52 0 54 5 53 43 55 66 53 102 49 106 3 105 0 100 1 60 0 25 1 3Z"/>
<path d="M5 6L48 5 49 99 6 100Z" fill="none" stroke="#ffdab1" stroke-width="2"/>
{lettering(27, 45, "散", 39, "#fff0c6", "brush", 700, "middle")}{lettering(27, 88, "修", 39, "#fff0c6", "brush", 700, "middle")}
</g>
<g transform="translate(308 256)">
<path stroke="{accent}" opacity=".78" stroke-width="2" d="M-243 -11h64m358 0h64"/>
<path d="M-251 -11l7-5 7 5-7 5zm488 0l7-5 7 5-7 5z" fill="{accent}"/>
{lettering(5, 1, "CWDONG404", 46 if compact else 36, ink, "small", 600, "middle", 8)}
</g></g>'''


def landscape(theme, w, horizon, compact, still):
    left, width = (267, 1586) if compact else (0, 1923)
    base = PAL[theme][0]
    air = "" if still else group(breeze.air(theme), 'class="event"')
    return f'''<g transform="scale({f(w / width)} {f(horizon / 818)}) translate(-{left} 0)">
<defs><linearGradient id="edge" x2="0" y2="1"><stop stop-color="{base}" stop-opacity="0"/>
<stop offset=".45" stop-color="{base}" stop-opacity=".3"/><stop offset=".93" stop-color="{base}" stop-opacity=".97"/><stop offset="1" stop-color="{base}"/></linearGradient></defs>
<image width="1923" height="818" preserveAspectRatio="none"
xlink:href="{art(theme)}"/>
{air}{inscribe(theme, compact)}
<rect x="0" y="687" width="1923" height="131" fill="url(#edge)"/><rect y="814" width="1923" height="5" fill="{base}"/></g>'''


def herbs():
    """每株以像素枝叶和花冠同时呈现等级，保留原来的一格一天。"""
    return """<defs>
<g id="leaf1"><path d="M9 18v-5H5v-2H3V9H1V5h5v2h2v3h2V8h2V6h2V4h5v5h-2v2h-3v2h-3v5Z"/>
<path fill="#caf4a9" d="M1 5h5v2H1zM14 4h5v2h-5z"/></g>
<g id="leaf2"><path d="M8 18v-3H5v-2H2V8h4v1h2v2h1V8H7V4h2V1h3v2h2v4h-2v4h2V9h2V8h3v5h-2v1h-3v2h-3v2Z"/>
<path fill="#d2fff2" d="M9 1h3v4H9zM2 8h4v2H2zM16 8h3v2h-3z"/></g>
<g id="leaf3"><path fill="#88d78b" d="M9 18v-2H5v-2H2v-4h4v1h2v2h1V8h2v5h2v-2h2v-1h3v4h-2v2h-5v2Z"/>
<path d="M7 1h6v2h3v5h-3v2H7V8H4V3h3Z"/><path fill="#fff4b1" d="M7 1h6v3H7zM6 4h3v3H6z"/>
<path fill="#f49b42" d="M8 8h5v2H8z"/></g>
<g id="leaf4"><path fill="#90d78d" d="M8 18v-1H4v-2H1v-4h4v1h2v2h2V9h2v5h2v-2h2v-1h4v4h-3v2h-5v1Z"/>
<path d="M5 10V8H2V2h4v2h2V1h4v3h2V2h4v6h-3v2h-3v2H8v-2Z"/>
<path fill="#ffad62" d="M4 5h3v2h2V3h2v4h2V5h3v3h-3v2H7V8H4z"/><path fill="#ffef98" d="M8 6h4v3H8z"/></g>
</defs>"""


def glyph(level, color):
    return f'<use xlink:href="#leaf{level}" fill="{color}"/>'


def plant(day, x, y, color, regrow, tour):
    """一行同时收起，水波到达后才露出新芽，长回这一天真实的花色。"""
    herb = at(-10, -18, glyph(day.level, color))
    attr = f'data-herb="{day.stamp}"'
    if not tour:
        return at(x + 10, y + 18, herb, attr=attr)
    cut = tour.cuts[day.stamp]
    t, u = tour.period, regrow
    attr += f' data-cut="{f(cut)}" data-regrow="{f(u)}"'
    # 收与长各有独立时刻，中间完全隐藏成熟的枝叶。不改贡献计数。
    unfold = a(
        "scale",
        t,
        [
            (cut, (1, 1)),
            (cut + 0.037, (1.26, 0.28)),
            (cut + 0.07, (0.3, 0.03)),
            (u, (0.36, 0.07)),
            (u + 0.18, (0.59, 0.53)),
            (u + 0.45, (1.05, 1.11)),
            (u + 0.72, (0.98, 0.96)),
            (u + 0.92, (1, 1)),
        ],
    )
    bow = a(
        "skewX",
        t,
        [
            (u, 0),
            (u + 0.21, -10),
            (u + 0.48, 5),
            (u + 0.88, 0),
        ],
    )
    visibility = op(t, [(cut, 1), (cut + 0.06, 0), (u, 0), (u + 0.16, 1)])
    seed = rect(
        -2,
        -8,
        4,
        4,
        "#e4b761",
        'rx="1" opacity="0" data-seed="1"',
        op(
            t,
            [
                (u - 0.08, 0),
                (u + 0.07, 1),
                (u + 0.25, 0),
            ],
        ),
    )
    light = rect(
        -11,
        -19,
        22,
        22,
        "url(#jade)" if day.level < 3 else "url(#gold)",
        'opacity="0"',
        op(t, [(u, 0), (u + 0.22, 0.93), (u + 0.57, 0.42), (u + 1.05, 0)]),
    )
    if day.level >= 2:
        light += star(6, -14, 6, "#fffac4", 0, op(t, [(u + 0.23, 0), (u + 0.43, 1), (u + 0.86, 0)]))
    flower = group(group(herb, "", unfold), 'data-stem="1"', visibility + bow)
    return at(x + 10, y + 18, seed + light + flower, attr=attr)


def sprig(x, y):
    """药圃题签的小像素灵芝。"""
    return f"""<g transform="translate({x} {y})">
<path d="M4 29h31v3H4zM9 25h20v4H9z" fill="#65977b"/>
<path d="M16 26v-8h-4v-4h5v2h3v-6h4v11h-4v5z" fill="#eed392"/>
<path d="M2 8h3V5h8v3h4v6H2zM18 6h3V3h5V0h10v3h3v7h-7V8h-4v5H18z" fill="#e68650"/>
<path d="M5 6h8v3H5zm16-3h5V0h10v3H26v3h-5z" fill="#ffcf81"/>
<path d="M3 12h12v3H3zm16-2h9v3h-9zm12-3h8v3h-8z" fill="#ffd89c"/>
</g>"""


def months(cells, start, end):
    marks = [
        (x - start, d.stamp.month) for (x, _), d in cells.items() if start <= x < end and d.stamp.day == 1
    ]
    if not marks or marks[0][0] >= 4:
        marks.insert(0, (0, next(d.stamp.month for (x, _), d in cells.items() if x == start)))
    return [
        (x, MONTHS[m - 1] + "月")
        for x, m in marks
        if x * 20 + len(MONTHS[m - 1] + "月") * 19 <= (end - start) * 20 + 6
    ]


def legend(x, y, mobile, leaves, ink):
    scale = 1.24 if mobile else 1.06
    parts = lettering(0, 0, "少", 18, ink, "note")
    for i, color in enumerate(leaves):
        parts += at(29 + i * 29, -18, glyph(i + 1, color), 1.13)
    parts += lettering(150, 0, "多", 18, ink, "note")
    return at(x, y, parts, scale, attr='aria-label="贡献从少到多"')


def inscription(normal, latest, x, y, compact, leaves, tour):
    """复原后再显示最近活跃日。总计始终可见。"""
    if latest is None:
        return normal
    s, t = tour.focus, tour.period
    hide = op(t, [(s - 0.3, 1), (s, 0), (s + 2.78, 0), (s + 3.09, 1)])
    reveal = op(t, [(s, 0), (s + 0.32, 1), (s + 2.42, 1), (s + 2.78, 0)])
    color = leaves[latest.level - 1]
    size = (22 if compact else 20) if latest.count < 10000 else 19
    label = f"{latest.stamp:%Y.%m.%d}  ·  {latest.count} 次贡献"
    focus = at(0, -19, glyph(latest.level, color), 1.17)
    focus += lettering(31, 0, label, size, "#ffe5a9", "note", 500)
    return group(normal, "", hide) + at(
        x,
        y,
        group(focus, 'opacity="0"', reveal),
        attr=f'data-focus="{latest.stamp}" data-value="{latest.count}"',
    )


def compose(days, stamp, theme, compact=False, still=False):
    cells, cols = arrange(days)
    count = sum(d.count for d in days)
    active = sum(bool(d.count) for d in days)
    night = theme == "night"
    base, shade, soil, *leaves = PAL[theme]
    mid = (cols + 1) // 2 if compact else cols
    ranges = [(0, mid), (mid, cols)] if compact else [(0, cols)]
    pad = 38 if compact else 44
    w = 20 * mid + pad * 2
    left, width = (267, 1586) if compact else (0, 1923)
    horizon = round(w * 818 / width)
    h = horizon + (500 if compact else 249)
    css = TYPE if still else TYPE + REDUCE
    label = SCENES[theme]
    description = (
        f"{TITLE}，CWDONG404。{label}里，青衫散修立于松下。灵草园一格一天，一株草代表一个有贡献的日子。"
        f"从青芽至朱花，依次对应 GitHub 的四个贡献等级。"
        f"过去一年共 {count} 次贡献，分布在 {active} 个活跃日。"
        f"{days[0].stamp} 至 {days[-1].stamp}。GitHub 贡献快照，{stamp} 北京时间。"
    )
    tops = [horizon + (95 + row * 202 if compact else 81) for row in range(len(ranges))]
    tour = bamboo.plan(cells, ranges, pad, tops, w) if active and not still else None
    effects = "" if still else breeze.gradients(theme)
    timing = ""
    if tour:
        description += "青竹蜂云剑出松间，一剑扫落一行灵草。剑过之后，腰间小绿瓶一滴灵液令药园复生。"
        timing = (
            f' data-sweeps="{len(tour.passes)}" data-period="{tour.period}" data-return="{f(tour.rest)}"'
            f' data-contact="{f(tour.contact)}" data-recent="{f(tour.focus)}"'
        )
    svg = [
        f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d"{timing}>
<title id="t">{TITLE} · CWDONG404 · {label}</title><desc id="d">{description}</desc>
<defs><clipPath id="scroll"><rect width="{w}" height="{h}" rx="{16 if compact else 14}"/></clipPath>
<linearGradient id="soil" x2="0" y2="1"><stop stop-color="{base}"/><stop offset="1" stop-color="{shade}"/></linearGradient>
<style>{css}</style>{effects}</defs>
<g clip-path="url(#scroll)"><rect width="{w}" height="{h}" fill="{base}"/>
<rect y="{horizon - 4}" width="{w}" height="{h - horizon + 4}" fill="url(#soil)"/>''',
        landscape(theme, w, horizon, compact, still),
        herbs(),
    ]
    top = horizon + (39 if compact else 33)
    title = "#fff0c5"
    grey = "#bdd5c7" if not night else "#b8d6de"
    muted = "#97bdaa" if not night else "#94b8c3"
    if theme == "dusk":
        grey, muted = "#eed6ca", "#c5a8b4"
    elif theme == "day":
        grey, muted = "#c9eae2", "#a3cfc5"
    svg.append(sprig(pad, top - 29))
    svg.append(lettering(pad + 51, top, "灵草园", 33, title, "brush", 700, spacing=4))
    recent_day = None if still else next((d for d in reversed(days) if d.count), None)
    if compact:
        motto = lettering(pad, h - 26, "一株灵草，一日贡献", 22, grey, "brush", 500, spacing=1)
        svg.append(inscription(motto, recent_day, pad, h - 26, True, leaves, tour))
        svg.append(legend(w - pad - 208, h - 26, True, leaves, grey))
    else:
        svg.append(rect(pad + 187, top - 23, 1, 23, muted, 'opacity=".5"'))
        hint = legend(pad + 213, top - 3, False, leaves, grey)
        svg.append(inscription(hint, recent_day, pad + 211, top - 3, False, leaves, tour))
    size = 23 if compact else 21
    num = size + 6
    recent = "" if compact else "近一年　"
    separator = " · " if compact else "　·　"
    if compact and len(str(count)) + len(str(active)) > 7:
        num, size = 22, 19
    svg.append(
        f'<text x="{w - pad}" y="{top - 2}" font-size="{size}" fill="{grey}" text-anchor="end" class="note">'
        f'{recent}<tspan fill="#ffdda0" font-weight="700" font-size="{num}" class="small">{count}</tspan> 次贡献'
        f'{separator}<tspan fill="#b6f2cf" font-weight="700" font-size="{num}" class="small">{active}</tspan> 个活跃日</text>'
    )
    # 同一池心、波速和钟表驱动水纹、花期与最新活跃日的回光。
    pond = ((breeze.LANDING[0] - left) * w / width, breeze.LANDING[1] * horizon / 818)
    speed = 178 if compact else 236
    latest = None
    for row, (a0, b) in enumerate(ranges):
        y = tops[row]
        for col, label in months(cells, a0, b):
            svg.append(lettering(pad + 20 * col + 1, y - 13, label, 20 if compact else 17, grey, "", 500))
        for k, label in ((1, "一"), (3, "三"), (5, "五")):
            svg.append(
                lettering(pad - 9, y + 20 * k + 16, label, 17 if compact else 15, muted, "", 500, "end")
            )
        # 只使用一个 SVG 时间原点。两畦均为带裁剪的组，周列坐标仍然连续。
        svg.append(
            f'<defs><clipPath id="field{row}"><rect x="{20 * a0}" y="0" '
            f'width="{20 * (b - a0)}" height="140"/></clipPath></defs>'
            f'<g class="bed" data-left="{a0}" data-right="{b}" '
            f'transform="translate({pad - 20 * a0} {y})" clip-path="url(#field{row})">'
        )
        herbs_out = []
        for (cx, cy), d in cells.items():
            if not a0 <= cx < b:
                continue
            x0, y0 = cx * 20, cy * 20
            xp, yp = pad + x0 - 20 * a0 + 10, y + y0 + 10
            svg.append(rect(x0 + 2, y0 + 2, 16, 16, soil, 'rx="3" ' + data_day(d)))
            if d.count:
                instant = breeze.arrival(xp, yp, pond, speed, tour) if tour else None
                if d is recent_day:
                    latest = (xp, yp, d)
                herbs_out.append(plant(d, x0, y0, leaves[d.level - 1], instant, tour))
        if tour:
            svg.append(breeze.field_wave(pond[0] - pad + 20 * a0, pond[1] - y, speed, night, tour))
        svg.extend(herbs_out)
        svg.append("</g>")
    if tour:
        sx, sy = w / width, horizon / 818
        overlay = group(breeze.dew(night, tour), f'transform="scale({f(sx)} {f(sy)}) translate(-{left} 0)"')
        overlay += bamboo.render(tour, night)
        overlay += breeze.highlight(latest, tour)
        svg.append(group(overlay, 'class="event"'))
    svg.append("</g></svg>\n")
    return "".join(svg)


def filename(theme, compact, still=False):
    return theme + ("-mobile" if compact else "") + ("-still" if still else "") + ".svg"


def scene_at(moment):
    """在执行时取北京时间。排队延迟跨过下一时段时直接显示新景。"""
    if moment.utcoffset() is None:
        raise ValueError("必须传入带时区的时间")
    hour = moment.astimezone(BEIJING).hour
    if 5 <= hour < 8:
        return "dawn"
    if 8 <= hour < 17:
        return "day"
    if 17 <= hour < 19:
        return "dusk"
    return "night"


def scene_change(moment, root=ROOT):
    """预检四个图片路径。返回新内容或 None，不写入工作区。"""
    theme = scene_at(moment)
    readme = root / "README.md"
    original = readme.read_bytes().decode("utf-8")
    sources = re.compile(r'(\b(?:src|srcset)="\./assets/valley/)([^"]+)(?=")')
    names = sorted(name for _, name in sources.findall(original))

    def variants(scene):
        return sorted(filename(scene, mobile, still) for mobile in (False, True) for still in (False, True))

    if not any(names == variants(scene) for scene in SCENES):
        raise ValueError("主页应恰好引用同一时段的四个版本，已保留原文件")
    target = variants(theme)
    for name in target:
        if not (root / "assets" / "valley" / name).is_file():
            raise FileNotFoundError(name)
    if names == target:
        return theme, None
    paths = dict(zip(names, target))
    return theme, sources.sub(lambda m: m[1] + paths[m[2]], original)


def switch_scene(moment, root=ROOT):
    """仅切换图片，保留题字、替代文本和原有换行符。"""
    theme, updated = scene_change(moment, root)
    if updated is not None:
        (root / "README.md").write_bytes(updated.encode("utf-8"))
    return theme


def calendar_due(moment, root=ROOT):
    """16 张画卷共用同一快照。比较最近一次应刷新的北京时间，允许错过整次调度。"""
    now = moment.astimezone(BEIJING)
    deadline = now.replace(hour=8, minute=17, second=0, microsecond=0)
    if now < deadline:
        deadline -= timedelta(days=1)
    with (root / "assets" / "valley" / "day.svg").open(encoding="utf-8") as src:
        header = src.read(2048)
    match = re.search(r"贡献快照，(\d{4}-\d\d-\d\d \d\d:\d\d) 北京时间", header)
    if not match:
        raise ValueError("画卷缺少贡献快照时间")
    snapshot = datetime.strptime(match[1], "%Y-%m-%d %H:%M").replace(tzinfo=BEIJING)
    return snapshot < deadline


def pending_updates(moment, root=ROOT):
    """只看当前实况，不依赖 GitHub 使用哪条 cron 唤醒任务。"""
    _, changed = scene_change(moment, root)
    refresh = calendar_due(moment, root)
    return changed is not None or refresh, refresh


def build(calendar, stamp, root=ROOT):
    days = parse(calendar)
    target = root / "assets" / "valley"
    results = {}
    for theme in SCENES:
        for compact in (False, True):
            for still in (False, True):
                name = filename(theme, compact, still)
                value = compose(days, stamp, theme, compact, still)
                ET.fromstring(value)
                results[name] = value
    target.mkdir(parents=True, exist_ok=True)
    for name, svg in results.items():
        (target / name).write_text(svg, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--plan", action="store_true", help="只读检查是否需要发布和更新贡献快照")
    group.add_argument("--switch", action="store_true", help="仅按当前北京时间切换首页，不请求贡献数据")
    group.add_argument("--login", help="GitHub 账号，通过标准输入接收 Actions 令牌")
    group.add_argument("--calendar", type=Path, help="仅含日期、次数和等级的 contributionCalendar JSON")
    args = parser.parse_args()
    if args.plan:
        publish, calendar = pending_updates(datetime.now(BEIJING))
        print("publish=" + str(publish).lower())
        print("calendar=" + str(calendar).lower())
        return
    if args.switch:
        now = datetime.now(BEIJING)
        theme = switch_scene(now)
        print(f"{now:%Y-%m-%d %H:%M} UTC+8 | {SCENES[theme]}")
        return
    if args.calendar:
        data = json.loads(args.calendar.read_text(encoding="utf-8"))
    else:
        token = sys.stdin.readline().strip()
        if not token:
            raise SystemExit("缺少 GitHub Actions 令牌")
        data = calendar_for(args.login, token)
    stamp = datetime.now(BEIJING).strftime("%Y-%m-%d %H:%M")
    build(data, stamp)
    days = parse(data)
    print(
        f"{days[0].stamp} .. {days[-1].stamp} | {sum(d.count for d in days)} contributions | "
        f"{sum(d.count > 0 for d in days)} active days | {stamp} UTC+8"
    )


if __name__ == "__main__":
    main()
