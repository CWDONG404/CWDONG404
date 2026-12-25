"""由 GitHub 的贡献日历生成 404 号观测站的四种贪吃蛇回放。只依赖 Python 标准库。"""
import argparse
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sys
from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
COLORS = ("#22335a", "#d87a62", "#ffac65", "#ffd37b", "#fff6c5")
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
MARKER = re.compile(r'(<!-- snake-updated -->)[^<\r\n]*(<!-- /snake-updated -->)')


@dataclass(frozen=True)
class Day:
    stamp: date
    count: int
    level: int


def calendar_for(login, token):
    """只查询每天的汇总，不查询仓库、提交列表或个人信息。"""
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "User-Agent": "station-404-contribution-calendar",
    })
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
    days = [Day(date.fromisoformat(item["date"]), item["contributionCount"],
                LEVELS.index(item["contributionLevel"]))
            for week in calendar["weeks"] for item in week["contributionDays"]]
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


def route(cells, cols):
    """从左至右，逐周访问所有亮格。动态规划决定每周先向上还是向下。"""
    targets = {x: [] for x in range(cols)}
    for (x, y), day in cells.items():
        if day.count:
            targets[x].append(y)
    # 每一周的出口是最高或最低的亮格。在空白周直接沿用前一周的高度。
    states = {3: (0, [])}
    for x, rows in targets.items():
        if not rows:
            continue
        low, high = min(rows), max(rows)
        options = {}
        for start, end in [(low, high), (high, low)]:
            options[end] = min((cost + abs(y - start) + high - low, stops + [(x, start, end)])
                               for y, (cost, stops) in states.items())
        states = options
    _, stops = min(states.values())
    turns = {x: (start, end) for x, start, end in stops}
    y = 3
    path = [(x, y) for x in range(-6, 0)]
    for x in range(cols):
        start, end = turns.get(x, (y, y))
        # 在前一列的出口高度进入本列。若正好落在本列跨度内，改由列间通道转向。
        if start != y:
            path.append((x - .5, y))
            path.append((x - .5, start))
        path.append((x, start))
        if end != start:
            step = 1 if end > start else -1
            path.extend((x, z) for z in range(start + step, end + step, step))
        y = end
    path.extend((x, y) for x in range(cols, cols + 6))
    return path


def motion(path):
    distances = [0]
    for a, b in zip(path, path[1:]):
        distances.append(distances[-1] + abs(b[0]-a[0]) + abs(b[1]-a[1]))
    span = distances[-1]
    speed = min(.155, max(.085, 19 / span))
    frames = []
    for i, ((x, y), dist) in enumerate(zip(path, distances)):
        if 0 < i < len(path) - 1:
            a, b = path[i-1], path[i+1]
            if a[0] == b[0] or a[1] == b[1]:
                continue
        frames.append(f"{dist/span*100:.5f}%{{transform:translate({20*x:g}px,{20*y:g}px)}}")
    duration = f"{span*speed:.5f}s"
    rules = ('@keyframes crawl{' + ''.join(frames) + '}'
             '@keyframes eat{0%{opacity:1}1.2%{opacity:.16}7%{opacity:.45}12%,100%{opacity:1}}'
             f'.part{{animation:crawl {duration} linear infinite}}'
             f'.food{{animation:eat {duration} linear infinite}}'
             '@media(prefers-reduced-motion:reduce){.part{display:none}.food{animation:none}}')
    parts = []
    for i, color in reversed(list(enumerate(("#d3fff3", "#89ffe3", "#50ebcc", "#32ccbd", "#1a9aa9", "#197598")))):
        size = 20 - i*1.5
        eyes = '<path d="M10 4h4v4h-4zm0 8h4v4h-4z" fill="#082042"/>' if i == 0 else ''
        parts.append(f'<g class="part" style="animation-delay:{(i-10)*speed:.5f}s">'
                     f'<rect x="{10-size/2}" y="{10-size/2}" width="{size}" height="{size}" '
                     f'rx="4" fill="{color}"/>{eyes}</g>')
    delays = {cell: ((10-d) % span) * -speed for cell, d in zip(path, distances)}
    return rules, ''.join(parts), delays


def text(x, y, value, size, color="#f7f4ef", weight=500, anchor="start", mono=False):
    prop = ' class="mono"' if mono else ''
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'fill="{color}" font-weight="{weight}"{prop}>{value}</text>')


def month_marks(cells, start, end):
    marks = [(x-start, d.stamp.month) for (x, _),d in cells.items()
             if start <= x < end and d.stamp.day == 1]
    first_month = next(d.stamp.month for (x, _),d in cells.items() if x == start)
    if not marks or marks[0][0] >= 3:
        marks.insert(0, (0, first_month))
    return [(x, m) for x,m in marks if x < end - start - 1]


def compose(days, mobile=False, still=False):
    cells, cols = arrange(days)
    active = sum(1 for d in days if d.count)
    total = sum(d.count for d in days)
    styles, snake, delays = ("", "", {}) if still else motion(route(cells, cols))
    mid = (cols + 1) // 2 if mobile else cols
    ranges = [(0, mid), (mid, cols)] if mobile else [(0, cols)]
    pad = 27 if mobile else 40
    w, h = (20*mid + pad*2, 514) if mobile else (20*cols + pad*2, 269)
    caption = f"过去一年共 {total} 次贡献，分布在 {active} 个活跃日。"
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">贡献日历 · {caption}</title><desc id="d">根据 GitHub 访客可见贡献绘制。亮格代表当天有贡献，颜色表示贡献等级。{days[0].stamp} 至 {days[-1].stamp}。</desc>
<defs><linearGradient id="panel" x2=".8" y2="1"><stop stop-color="#101938"/><stop offset="1" stop-color="#0b132c"/></linearGradient>
<style>text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif}}.mono{{font-family:Consolas,ui-monospace,"Liberation Mono",monospace}}{styles}</style></defs>
<rect width="{w}" height="{h}" rx="16" fill="url(#panel)"/>''']
    # 小蛇图标与回放头部对应。图外的文字始终是静态统计，不是已经吃掉的格数。
    top = 55 if mobile else 54
    svg += [f'<g transform="translate({pad} {top-24})"><path fill="#62e9d4" d="M0 14h10v10H0zm12 0h10v10H12zm0-12h10v10H12z"/>'
            '<rect x="24" width="15" height="13" rx="2" fill="#bcffeb"/>'
            '<path fill="#101b36" d="M33 2h3v3h-3zm0 6h3v3h-3z"/></g>',
            text(pad+53,top,'贡献日历',29 if mobile else 30,weight=700)]
    if mobile:
        svg += [text(w-pad,top-1,'过去一年',23,'#a1b4dc',anchor='end')]
        y = 105
    else:
        svg += [text(pad+201,top-1,'过去一年',21,'#a1b4dc')]
        y = top
    # 数字宽度按实际位数计算，避免从两位数增加到四位数时重叠。
    gap = 35 if mobile else 36
    unit = 24 if mobile else 23
    numsize = 32
    width = (len(str(active))+len(str(total)))*19.5 + unit*7 + 18 + gap
    x = pad if mobile else w - pad - width
    for n, label, color in ((total, '次贡献', '#ffca86'),(active,'个活跃日','#8aefdc')):
        svg.append(text(round(x),y,n,numsize,color,700,mono=True))
        x += len(str(n))*19.5 + 9
        svg.append(text(round(x),y-1,label,unit,'#e3eafc'))
        x += len(label)*unit + gap
    if mobile:
        svg.append(f'<path d="M{pad} 127H{w-pad}" stroke="#2b3c61" stroke-width="2"/>')
    else:
        svg.append(f'<path d="M{pad} 75H{w-pad}" stroke="#2b3c61" stroke-width="2"/>')
    for row, (a,b) in enumerate(ranges):
        y = 176+row*176 if mobile else 109
        for col, num in month_marks(cells, a,b):
            svg.append(text(pad+20*col+1,y-11,f'{num}月',20 if mobile else 18,"#b6c8ea"))
        svg.append(f'<svg x="{pad}" y="{y}" width="{20*(b-a)}" height="140" '
                   f'viewBox="{20*a} 0 {20*(b-a)} 140" overflow="hidden">')
        for (cx,cy),d in cells.items():
            if a <= cx < b:
                effect = ''
                if d.count and not still:
                    effect = f' class="food" style="animation-delay:{delays[cx,cy]:.5f}s"'
                svg.append(f'<rect x="{cx*20+2}" y="{cy*20+2}" width="16" height="16" rx="3" '
                           f'fill="{COLORS[d.level]}"{effect}/>')
        svg.append(snake + '</svg>')
    svg.append('</svg>\n')
    result = ''.join(svg)
    ET.fromstring(result)
    return result


def build(calendar, timestamp, root=ROOT):
    days = parse(calendar)
    file = root / 'README.md'
    current = file.read_text(encoding='utf-8')
    if any(current.count(marker) != 1 for marker in ('<!-- snake-updated -->', '<!-- /snake-updated -->')):
        raise ValueError('README 中必须只有一对日期标记')
    updated, count = MARKER.subn(lambda m: m[1]+timestamp+m[2], current)
    if count != 1:
        raise ValueError('README 中的日期标记有误')
    variants = {}
    for mobile in (False, True):
        for still in (False, True):
            stem = 'log' + ('-mobile' if mobile else '') + ('-still' if still else '')
            variants[root / 'assets' / 'station' / f'{stem}.svg'] = compose(days, mobile, still)
    for path, xml in variants.items():
        path.write_text(xml, encoding='utf-8', newline='\n')
    file.write_text(updated, encoding='utf-8', newline='\n')
    print(f"{days[0].stamp} .. {days[-1].stamp} | {sum(d.count for d in days)} contributions | "
          f"{sum(d.count > 0 for d in days)} active days | {timestamp} UTC+8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--login', help='GitHub 账号，通过标准输入接收 Actions 令牌')
    group.add_argument('--calendar', type=Path, help='只包含日期、次数和等级的 contributionCalendar JSON')
    args = parser.parse_args()
    if args.calendar:
        data = json.loads(args.calendar.read_text(encoding='utf-8'))
    else:
        token = sys.stdin.readline().strip()
        if not token:
            raise SystemExit('缺少 GitHub Actions 令牌')
        data = calendar_for(args.login, token)
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
    build(data, stamp)
