"""凡人修仙。把 GitHub 的匿名贡献日历绘成灵草园，只依赖 Python 标准库。"""
import argparse
from base64 import b64encode
from functools import lru_cache
from xml.sax.saxutils import escape
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from time import sleep
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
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
    request = Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": "Bearer " + token, "Content-Type": "application/json",
        "User-Agent": "valley-contribution-calendar",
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
            if min(start, end) <= y <= max(start, end):
                path.append((x - .5, y))
                path.append((x - .5, start))
            else:
                path.append((x, y))
        path.append((x, start))
        if end != start:
            step = 1 if end > start else -1
            path.extend((x, z) for z in range(start + step, end + step, step))
        y = end
    path.extend((x, y) for x in range(cols, cols + 6))
    return path


ART = ROOT / 'assets' / 'valley' / 'art'
MONTHS = '一 二 三 四 五 六 七 八 九 十 十一 十二'.split()
PAL = {
    'dawn': ('#102e2c', '#163b34', '#23483e', '#76bf89', '#9de3a5', '#f1d773', '#ffa96a'),
    'night': ('#051e29', '#092836', '#123747', '#54c5ac', '#92e6c9', '#f9db84', '#ff995a')
}
TYPE = """text{font-family:"Songti SC","STSong","SimSun","Noto Serif CJK SC",serif}
.small{font-family:Georgia,"Times New Roman",serif;font-variant-numeric:lining-nums}
.brush{font-family:"Kaiti SC","STKaiti","KaiTi","Songti SC","Noto Serif CJK SC",serif}
.note{font-family:"PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif}"""
AIR = """@keyframes wisp{0%,100%{opacity:.12;transform:translate(0,0)}31%{opacity:.88;transform:translate(12px,-23px)}62%{opacity:.47;transform:translate(-8px,-29px)}85%{opacity:.15;transform:translate(-12px,-9px)}}
@keyframes glint{0%,62%,100%{opacity:.12}73%{opacity:1}84%{opacity:.18}}
@keyframes stream{to{stroke-dashoffset:-68}}
@keyframes lantern{0%,100%{opacity:.42}32%{opacity:.65}51%{opacity:.45}79%{opacity:.76}}
.glow{animation:lantern 4s ease-in-out infinite}
.river{stroke-dasharray:13 24 3 28;animation:stream 1.25s linear infinite}
.fall{stroke-dasharray:14 54;animation:stream 1.06s linear infinite}
.flare{animation:glint 5.8s ease-in-out infinite}
.mote{animation:wisp 6s ease-in-out infinite}"""
REDUCE = """@media(prefers-reduced-motion:reduce){*{animation:none!important}.s{display:none}}"""


@lru_cache
def art(name):
    return 'data:image/webp;base64,' + b64encode((ART / (name + '.webp')).read_bytes()).decode()


def lettering(x, y, s, size, ink, face='', weight=500, anchor='start', spacing=0):
    return (f'<text x="{x}" y="{y}" class="{face}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{spacing}" fill="{ink}">{escape(str(s))}</text>')


def inscribe(night, compact):
    # 题字以透明度蒙版着墨。山色和月色各用一种墨色，不用客户端安装书法字体。
    ink = '#fff1cd' if night else '#183632'
    accent = '#efce96' if night else '#674f3a'
    x, y, scale = (325, 70, .93) if compact else (107, 90, 1)
    return f'''<g transform="translate({x} {y}) scale({scale})">
<defs><mask id="brush" x="0" y="0" width="614" height="206" maskUnits="userSpaceOnUse" style="mask-type:alpha">
<image x="0" y="0" width="614" height="206" preserveAspectRatio="none"
xlink:href="{art('ink')}"/>
</mask></defs>
<rect width="614" height="206" fill="{ink}" mask="url(#brush)"/>
<g transform="translate(630 85) rotate(2)">
<path fill="#b84430" d="M3 1L52 0 54 5 53 43 55 66 53 102 49 106 3 105 0 100 1 60 0 25 1 3Z"/>
<path d="M5 6L48 5 49 99 6 100Z" fill="none" stroke="#ffdab1" stroke-width="2"/>
{lettering(27,45,'散',39,'#fff0c6','brush',700,'middle')}{lettering(27,88,'修',39,'#fff0c6','brush',700,'middle')}
</g>
<g transform="translate(308 256)">
<path stroke="{accent}" opacity=".78" stroke-width="2" d="M-243 -11h64m358 0h64"/>
<path d="M-251 -11l7-5 7 5-7 5zm488 0l7-5 7 5-7 5z" fill="{accent}"/>
{lettering(5,1,'CWDONG404',46 if compact else 36,ink,'small',600,'middle',8)}
</g></g>'''


def atmosphere(night):
    # 只有空气、水和灯火带有循环。人物与远山保持原画的轮廓。
    spots = [(1142,706),(1218,591),(1493,736),(1626,641),(1557,562),(1682,537),
             (1781,460),(1870,559),(1764,718),(177,624),(334,674),(541,748),
             (1275,699),(1618,727),(1545,520),(142,573),(1077,673),(459,694)]
    accents = ['#b5ffe6','#e9ffb4','#fff3a6'] if night else ['#ffe8a4','#fbffcc','#ffe09c']
    glow = f'''<defs><radialGradient id="amber"><stop stop-color="#fff4ad" stop-opacity=".94"/>
<stop offset=".38" stop-color="#ff942d" stop-opacity=".42"/><stop offset="1" stop-color="#ffb94a" stop-opacity="0"/></radialGradient></defs>
<circle class="glow" cx="1698" cy="408" r="{49 if night else 32}" fill="url(#amber)" opacity=".5"/>
<g fill="none" stroke-linecap="butt" opacity="{.62 if night else .54}" stroke="#eaffff">
<path class="fall" d="M1077 418v115m9-108v103m-15-105v90" stroke-width="3"/>
<path class="fall" d="M1082 419v104m-10-68v102m660 39v34m67 107v73" style="animation-delay:-.61s" stroke-width="4"/>
<path class="river" d="M563 647h54m-8-29h39m-56-17h37m1035 56h72m-14 24h49" stroke-width="3" opacity=".8"/></g>'''
    dots = []
    for i,(x,y) in enumerate(spots):
        r = (4,6,5,4,7)[i%5]
        color = accents[i%3]
        dots.append(f'<g transform="translate({x} {y})"><g class="mote" opacity=".58" '
                    f'style="animation-duration:{4+i%7*.61:.2f}s;animation-delay:-{i*1.29:.2f}s">'
                    f'<rect x="-{r}" y="-{r}" width="{3*r}" height="{3*r}" fill="{color}" opacity=".13"/>'
                    f'<rect width="{r}" height="{r}" fill="{color}"/></g></g>')
    if night:
        for i,(x,y) in enumerate([(55,236),(213,37),(487,76),(658,64),(815,170),
                                   (775,313),(880,53),(980,183),(1156,71),(1122,238)]):
            dots.append(f'<path d="M{x} {y}v12m-6-6h12" stroke-width="3" stroke="#f6fff3" opacity=".4" '
                        f'class="flare" style="animation-delay:-{i*.79:.2f}s"/>')
    return glow + ''.join(dots)


def landscape(theme, w, horizon, compact, still):
    night = theme == 'night'
    x, width = (267, 1586) if compact else (0, 1923)
    base = PAL[theme][0]
    return f'''<svg x="0" y="0" width="{w}" height="{horizon}" viewBox="{x} 0 {width} 818" preserveAspectRatio="none" overflow="hidden">
<defs><linearGradient id="edge" x2="0" y2="1"><stop stop-color="{base}" stop-opacity="0"/>
<stop offset=".47" stop-color="{base}" stop-opacity=".32"/><stop offset=".89" stop-color="{base}" stop-opacity=".96"/><stop offset="1" stop-color="{base}"/></linearGradient></defs>
<image width="1923" height="818" preserveAspectRatio="none"
xlink:href="{art(theme)}"/>
{inscribe(night,compact)}
{'' if still else atmosphere(night)}
<rect x="0" y="655" width="1923" height="151" fill="url(#edge)"/><rect y="802" width="1923" height="17" fill="{base}"/></svg>'''


def snake(path):
    distance = [0]
    for a,b in zip(path,path[1:]):
        distance.append(distance[-1] + abs(a[0]-b[0])+abs(a[1]-b[1]))
    span = distance[-1]
    tick = min(.195,max(.095,22/span))
    frames = []
    for i, ((x,y), d) in enumerate(zip(path,distance)):
        if 0 < i < len(path)-1:
            a,b = path[i-1], path[i+1]
            if a[0] == b[0] or a[1] == b[1]:
                continue
        frames.append(f"{100*d/span:.5f}%{{transform:translate({20*x:g}px,{20*y:g}px)}}")
    duration = f"{span*tick:.6f}s"
    css = ('@keyframes travel{' + ''.join(frames) + '}'
           '@keyframes pick{0%{opacity:1}1.4%{opacity:.15}5%{opacity:.36}12%,100%{opacity:1}}'
           f'.s{{animation:travel {duration} linear infinite}}'
           f'.sprout{{animation:pick {duration} linear infinite}}')
    # 尾巴和头共用一条匀速轨迹，延迟量随每格时长一起调整。
    parts = []
    colors = ('#fff9dc','#fcf1c4','#ffe7a1','#f4c671','#dba567','#bc8156')
    for i,c in reversed(list(enumerate(colors))):
        size = 19-i*1.85
        eye = ('<path d="M11 4h4v4h-4zm0 8h4v4h-4z" fill="#612a1e"/>'
               '<path d="M4 8h3v4H4z" fill="#e39147"/>') if i==0 else ''
        parts.append(f'<g class="s" style="animation-delay:{(i*.89-11)*tick:.6f}s">'
                     f'<rect x="{10-size/2:g}" y="{10-size/2:g}" width="{size:g}" height="{size:g}" '
                     f'rx="4" fill="{c}"/>{eye}</g>')
    delay = {cell: -((11-d)%span)*tick for cell,d in zip(path,distance)}
    return css, ''.join(parts), delay

def herbs():
    """每株草对应有贡献的一天，四种长势和颜色分别匹配 GitHub 的四级色阶。"""
    return '''<defs>
<path id="leaf1" d="M1 5h5v2h2v3h2V6h2V4h6v5h-2v2h-4v2h-2v5H7v-6H4v-2H1z"/>
<path id="leaf2" d="M1 3h6v2h2v5h2V6h2V4h6v6h-3v2h-5v5H8v-4H5v-2H2V9H1zM12 1h3v2h-3z"/>
<path id="leaf3" d="M7 2h6v2h2v4h-3v2h-1v3h2v-2h5v4h-3v2H5v-2H2v-4h5v2h2v-3H8V8H5V4h2z"/>
<path id="leaf4" d="M8 1h4v3h3V3h3v6h-3v2h-4v2h4v-1h4v4h-4v2H5v-2H1v-4h4v1h4v-2H5V9H2V3h3v1h3z"/>
</defs>'''


def sprig(x, y):
    """药圃题签的小像素灵芝。"""
    return f'''<g transform="translate({x} {y})">
<path d="M4 29h31v3H4zM9 25h20v4H9z" fill="#65977b"/>
<path d="M16 26v-8h-4v-4h5v2h3v-6h4v11h-4v5z" fill="#eed392"/>
<path d="M2 8h3V5h8v3h4v6H2zM18 6h3V3h5V0h10v3h3v7h-7V8h-4v5H18z" fill="#e68650"/>
<path d="M5 6h8v3H5zm16-3h5V0h10v3H26v3h-5z" fill="#ffcf81"/>
<path d="M3 12h12v3H3zm16-2h9v3h-9zm12-3h8v3h-8z" fill="#ffd89c"/>
</g>'''


def months(cells, start, end):
    marks = [(x-start, d.stamp.month) for (x,_),d in cells.items()
             if start <= x < end and d.stamp.day==1]
    if not marks or marks[0][0] >= 4:
        marks.insert(0,(0,next(d.stamp.month for (x,_),d in cells.items() if x==start)))
    return [(x,MONTHS[m-1]+'月') for x,m in marks if x*20 + len(MONTHS[m-1]+'月')*19 <= (end-start)*20+6]


def compose(days, stamp, theme, compact=False, still=False):
    cells,cols = arrange(days)
    count = sum(d.count for d in days)
    active = sum(bool(d.count) for d in days)
    base, shade, soil, *leaves = PAL[theme]
    mid = (cols+1)//2 if compact else cols
    ranges = [(0,mid),(mid,cols)] if compact else [(0,cols)]
    pad = 29 if compact else 39
    w = 20*mid + pad*2
    horizon = round(w*818 / (1586 if compact else 1923))
    h = horizon + (435 if compact else 231)
    animation, spirit, delays = ('','',{}) if still else snake(route(cells,cols))
    css = TYPE if still else TYPE + AIR + animation + REDUCE
    label = '月夜' if theme=='night' else '朝霞'
    description = (f'凡人修仙，CWDONG404。{label}里，青衫散修立于松下。灵草园中一株草代表一个有贡献的日子。'
                   f'过去一年共 {count} 次贡献，分布在 {active} 个活跃日。'
                   f'{days[0].stamp} 至 {days[-1].stamp}。GitHub 贡献快照，{stamp} 北京时间。')
    svg = [f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">凡人修仙 · CWDONG404 · {label}</title><desc id="d">{description}</desc>
<defs><clipPath id="scroll"><rect width="{w}" height="{h}" rx="{16 if compact else 14}"/></clipPath>
<linearGradient id="soil" x2="0" y2="1"><stop stop-color="{base}"/><stop offset="1" stop-color="{shade}"/></linearGradient>
<style>{css}</style></defs>
<g clip-path="url(#scroll)"><rect width="{w}" height="{h}" fill="{base}"/>
<rect y="{horizon-4}" width="{w}" height="{h-horizon+4}" fill="url(#soil)"/>''',
           landscape(theme,w,horizon,compact,still),herbs()]
    top = horizon + (17 if compact else 8)
    title = '#fff0c5'
    grey = '#bfd3c7' if theme=='dawn' else '#b3cfd3'
    svg.append(sprig(pad, top-29))
    svg.append(lettering(pad+51,top,'灵草园',33,title,'brush',700,spacing=4))
    # 数字和标签共用一个右对齐的文本流，不为不同位数硬编码坐标。
    size = 24 if compact else 21
    num = size+6
    recent = '' if compact else '近一年　'
    separator = ' · ' if compact else '　·　'
    if compact and len(str(count))+len(str(active)) > 7:
        num = size = 21
    svg.append(f'<text x="{w-pad}" y="{top-2}" font-size="{size}" fill="{grey}" text-anchor="end" class="note">'
               f'{recent}<tspan fill="#ffdda0" font-weight="700" font-size="{num}" class="small">{count}</tspan> 次贡献'
               f'{separator}<tspan fill="#b6f2cf" font-weight="700" font-size="{num}" class="small">{active}</tspan> 个活跃日</text>')
    for row,(a,b) in enumerate(ranges):
        y = horizon + (72+row*188 if compact else 58)
        for col, label in months(cells,a,b):
            svg.append(lettering(pad+20*col+1,y-12,label,19 if compact else 17,grey,'',500))
        svg.append(f'<svg class="bed" x="{pad}" y="{y}" width="{20*(b-a)}" height="140" '
                   f'viewBox="{20*a} 0 {20*(b-a)} 140" overflow="hidden">')
        for (cx,cy),d in cells.items():
            if a <= cx < b:
                x0,y0 = cx*20, cy*20
                svg.append(f'<rect x="{x0+2}" y="{y0+2}" width="16" height="16" rx="3" fill="{soil}"/>')
                if d.count:
                    style = '' if still else f' class="sprout" style="animation-delay:{delays[cx,cy]:.6f}s"'
                    svg.append(f'<use x="{x0}" y="{y0}" xlink:href="#leaf{d.level}" '
                               f'fill="{leaves[d.level-1]}"{style}/>')
        svg.append(spirit+'</svg>')
    svg.append('</g></svg>\n')
    return ''.join(svg)


def filename(theme, compact, still=False):
    return theme + ('-mobile' if compact else '') + ('-still' if still else '') + '.svg'


def build(calendar, stamp, root=ROOT):
    days = parse(calendar)
    target = root / 'assets' / 'valley'
    results = {}
    for theme in ('dawn','night'):
        for compact in (False,True):
            for still in (False,True):
                name = filename(theme,compact,still)
                value = compose(days,stamp,theme,compact,still)
                ET.fromstring(value)
                results[name] = value
    target.mkdir(parents=True,exist_ok=True)
    for name,svg in results.items():
        (target / name).write_text(svg,encoding='utf-8',newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--login', help='GitHub 账号，通过标准输入接收 Actions 令牌')
    group.add_argument('--calendar', type=Path, help='仅含日期、次数和等级的 contributionCalendar JSON')
    args = parser.parse_args()
    if args.calendar:
        data = json.loads(args.calendar.read_text(encoding='utf-8'))
    else:
        token = sys.stdin.readline().strip()
        if not token:
            raise SystemExit('缺少 GitHub Actions 令牌')
        data = calendar_for(args.login,token)
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
    build(data,stamp)
    days = parse(data)
    print(f"{days[0].stamp} .. {days[-1].stamp} | {sum(d.count for d in days)} contributions | "
          f"{sum(d.count > 0 for d in days)} active days | {stamp} UTC+8")


if __name__ == '__main__':
    main()
