"""凡人修仙。把 GitHub 的匿名贡献日历绘成《散修志 · 百日渡》，只依赖 Python 标准库。"""
import argparse
from teacup import compose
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


def filename(theme, compact, still=False):
    return theme + ('-mobile' if compact else '') + ('-still' if still else '') + '.svg'


def build(calendar, stamp, root=ROOT):
    days = parse(calendar)
    target = root / 'assets' / 'teacup'
    results = {}
    for theme in ('dawn','night'):
        for compact in (False,True):
            for still in (False,True):
                name = filename(theme,compact,still)
                value = compose(days,stamp,theme == 'night',compact,still)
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
