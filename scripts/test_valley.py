"""离线核对日历、整行横扫与复生、移动分畦和静态回退。"""

import json
import re
import unittest
from contextlib import redirect_stderr
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from io import StringIO
from itertools import pairwise
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import bamboo
import breeze
import valley


def fixture(length=370, mode="sparse", first=date(2025, 12, 21)):
    rows = []
    for i in range(length):
        level = 0
        if mode == "full" or (mode == "sparse" and (i % 9 == 0 or i in (2, 4, 6, 9, 16, 17, length - 1))):
            level = 1 + (i % 4)
        rows.append(
            {
                "date": (first + timedelta(days=i)).isoformat(),
                "contributionCount": level,
                "contributionLevel": valley.LEVELS[level],
            }
        )
    return {
        "totalContributions": sum(d["contributionCount"] for d in rows),
        "weeks": [{"contributionDays": rows[i : i + 7]} for i in range(0, length, 7)],
    }


class ValleyTests(unittest.TestCase):
    def test_sunday_first_and_year_boundaries(self):
        for first in (date(2025, 12, 21), date(2027, 1, 2), date(2028, 2, 29)):
            for n in (365, 366, 370, 371, 372):
                days = valley.parse(fixture(n, first=first))
                cells, cols = valley.arrange(days)
                self.assertEqual(len(cells), len(days))
                self.assertTrue(53 <= cols <= 54)
                for (x, y), d in cells.items():
                    self.assertEqual(y, (d.stamp.weekday() + 1) % 7)
                    self.assertEqual(x, ((first.weekday() + 1) % 7 + (d.stamp - first).days) // 7)

    def test_rejects_partial_or_corrupt_snapshots(self):
        for key, value in [
            ("date", "2025-12-22"),
            ("contributionLevel", "INVALID"),
            ("contributionCount", -5),
            ("contributionCount", 0),
        ]:
            m = fixture()
            m["weeks"][0]["contributionDays"][0][key] = value
            with self.assertRaises(ValueError):
                valley.parse(m)
        with self.assertRaises(ValueError):
            valley.parse(fixture(360))
        for invalid in (-1, True, None, "42"):
            m = fixture()
            m["totalContributions"] = invalid
            with self.subTest(total=invalid), self.assertRaises(ValueError):
                valley.parse(m)

    def test_daily_cells_win_when_github_total_differs(self):
        calendar = fixture(365, first=date(2025, 12, 28))
        expected = valley.parse(calendar)
        daily = sum(d.count for d in expected)
        for delta in (5, -5, 0):
            calendar["totalContributions"] = daily + delta
            log = StringIO()
            with self.subTest(delta=delta), redirect_stderr(log):
                days = valley.parse(calendar)
                self.assertEqual(days, expected)
                if delta:
                    self.assertIn("::warning::", log.getvalue())
                    self.assertIn(str(daily + delta), log.getvalue())
                    self.assertIn(str(daily), log.getvalue())
                else:
                    self.assertEqual(log.getvalue(), "")
                svg = valley.compose(days, "2026-12-27 08:48", "day")
                self.assertIn(f"共 {daily} 次贡献", svg)
                self.assertEqual(svg.count('data-herb="'), sum(d.count > 0 for d in days))

    def test_pixel_sword(self):
        self.assertGreaterEqual((bamboo.TIP - bamboo.GUARD) / bamboo.TIP, 0.8)
        self.assertGreater(bamboo.LENGTH, 180)
        for dark in (False, True):
            art = ET.fromstring(bamboo.blade(dark))
            self.assertEqual(art.get("data-weapon"), "青竹蜂云剑")
            self.assertTrue(art.findall("rect"))

    def test_visible_days_herbs_and_single_sword(self):
        for mode in ("empty", "sparse", "full"):
            days = valley.parse(fixture(372, mode))
            cells, _ = valley.arrange(days)
            for theme in valley.PAL:
                for compact in (False, True):
                    for still in (False, True):
                        with self.subTest(mode=mode, theme=theme, mobile=compact, still=still):
                            svg = valley.compose(days, "2026-12-27 12:34", theme, compact, still)
                            root = ET.fromstring(svg)
                            self.assertIn(f"{sum(d.count for d in days)} 次贡献", svg)
                            self.assertIn(f"{sum(bool(d.count) for d in days)} 个活跃日", svg)
                            self.assertIn("2026-12-27 12:34", svg)
                            self.assertFalse(root.findall(".//{*}svg"), "画卷只能有一个时间原点")
                            self.assertEqual(len(root.findall(".//{*}image")), 2)
                            self.assertNotRegex(svg, r"<script|foreignObject|<a |onload=|javascript:")
                            ids = [n.get("id") for n in root.iter() if n.get("id")]
                            self.assertEqual(len(ids), len(set(ids)))
                            for link in set(re.findall(r'href="([^"]+)"', svg)):
                                if not link.startswith("data:image/webp;base64,"):
                                    self.assertIn(link, {"#" + key for key in ids})
                            beds = root.findall('.//{*}g[@class="bed"]')
                            self.assertEqual(len(beds), 2 if compact else 1)
                            squares, plants = {}, {}
                            for bed in beds:
                                left, right = int(bed.get("data-left")), int(bed.get("data-right"))
                                for slot in bed.findall("{*}rect[@data-day]"):
                                    x, y = int(slot.get("x")), int(slot.get("y"))
                                    xy = x // 20, y // 20
                                    self.assertTrue(left <= xy[0] < right and 0 <= y < 140)
                                    self.assertNotIn(xy, squares)
                                    squares[xy] = (
                                        slot.get("data-day"),
                                        int(slot.get("data-count")),
                                        int(slot.get("data-level")),
                                    )
                                for plant in bed.findall("{*}g[@data-herb]"):
                                    x, y = map(int, re.findall(r"\d+", plant.get("transform")))
                                    xy = x // 20, y // 20
                                    self.assertTrue(left <= xy[0] < right and 0 <= y < 140)
                                    self.assertNotIn(xy, plants)
                                    marks = plant.findall(".//{*}use")
                                    self.assertEqual(len(marks), 1)
                                    ref = marks[0].get("{http://www.w3.org/1999/xlink}href")
                                    plants[xy] = (plant.get("data-herb"), ref, marks[0].get("fill"))
                            self.assertEqual(
                                squares, {p: (str(d.stamp), d.count, d.level) for p, d in cells.items()}
                            )
                            self.assertEqual(
                                plants,
                                {
                                    p: (str(d.stamp), f"#leaf{d.level}", valley.PAL[theme][d.level + 2])
                                    for p, d in cells.items()
                                    if d.count
                                },
                            )
                            self.assertEqual("<animate" in svg, not still)
                            scenes = root.findall('.//*[@data-scene="bamboo-sword"]')
                            active = any(d.count for d in days) and not still
                            self.assertEqual(len(scenes), int(active))
                            self.assertEqual(
                                len(root.findall('.//*[@data-weapon="青竹蜂云剑"]')), int(active)
                            )
                            self.assertEqual(len(root.findall(".//*[@data-droplet]")), int(active))
                            self.assertEqual(
                                len(root.findall(".//*[@data-seed]")), len(plants) if active else 0
                            )
                            self.assertNotRegex(
                                svg, "[鹤]|七十二|data-messenger|data-blade|data-gold|data-feather"
                            )
                            if active:
                                self.check_hits(root, scenes[0], beds)

    def check_hits(self, root, sword, beds):
        # 从最终 SVG 反算剑尖到达行末的时刻，整排同步、下一排未动。
        period = float(root.get("data-period"))
        impact = float(root.get("data-contact"))
        rest = float(root.get("data-return"))
        motion = sword.find('./{*}animateTransform[@type="translate"]')
        times = [period * float(x) for x in motion.get("keyTimes").split(";")]
        frames = [tuple(map(float, p.split())) for p in motion.get("values").split(";")]
        self.assertEqual(len(frames), len(times))
        self.assertLess(rest, impact)
        self.assertLess(impact, period)
        tracks = {g.get("data-sweep"): g for g in root.findall(".//*[@data-sweep]")}
        rows = {}
        for index, bed in enumerate(beds):
            tx, ty = map(int, re.findall(r"-?\d+", bed.get("transform")))
            for plant in bed.findall("{*}g[@data-herb]"):
                cut = float(plant.get("data-cut"))
                grow = float(plant.get("data-regrow"))
                x, y = map(int, re.findall(r"\d+", plant.get("transform")))
                self.assertTrue(0 < tx + x < int(root.get("width")))
                row = f"{index}-{y // 20}"
                self.assertEqual(rows.setdefault(row, cut), cut)
                trail = tracks[row]
                self.assertEqual(cut, float(trail.get("data-strike")))
                self.assertLess(cut + 0.24, rest)
                self.assertLess(impact, grow)
                self.assertLess(grow + 0.92, period)
                j = next(j for j, t in enumerate(times) if t > cut)
                xa, ya = frames[j - 1]
                xb, yb = frames[j]
                self.assertEqual(ya, y + ty - 8)
                self.assertEqual(yb, ya)
                direction = int(trail.get("data-direction"))
                self.assertGreater(direction * (xb - xa), 0)
                edge = int(bed.get("data-right" if direction == 1 else "data-left")) * 20 + tx
                arrive = times[j - 1] + (edge - xa) / (xb - xa) * (times[j] - times[j - 1])
                self.assertAlmostEqual(arrive, cut, delta=0.0006)
                opacity = plant.find('.//*[@data-stem]/{*}animate[@attributeName="opacity"]')
                stops = [period * float(t) for t in opacity.get("keyTimes").split(";")]
                self.assertEqual(opacity.get("values"), "1;1;0;0;1;1")
                self.assertAlmostEqual(stops[1], cut, delta=0.0006)
                self.assertAlmostEqual(stops[2], cut + 0.06, delta=0.0006)
                self.assertAlmostEqual(stops[3], grow, delta=0.0006)
        self.assertEqual(set(tracks), set(rows))
        self.assertEqual(len(set(rows.values())), len(rows))
        self.assertEqual(int(root.get("data-sweeps")), len(rows))

    def test_latest_visible_day_instead_of_assuming_today(self):
        for delta in (0, 7, 94, 196, 357, None):
            cal = fixture(mode="empty")
            stamp = None
            if delta is not None:
                row = [d for w in cal["weeks"] for d in w["contributionDays"]][-1 - delta]
                row.update(contributionCount=15, contributionLevel=valley.LEVELS[3])
                stamp = row["date"]
                cal["totalContributions"] = 15
            for compact in [True, False]:
                root = ET.fromstring(valley.compose(valley.parse(cal), "t", "night", compact))
                labels = root.findall(".//*[@data-focus]")
                markers = root.findall(".//*[@data-latest]")
                self.assertEqual(len(labels), int(stamp is not None))
                self.assertEqual(len(markers), len(labels))
                if stamp:
                    self.assertEqual(labels[0].get("data-focus"), stamp)
                    self.assertEqual(labels[0].get("data-value"), "15")
                    self.assertIn(stamp.replace("-", "."), "".join(labels[0].itertext()))
                    self.assertEqual(markers[0].get("data-latest"), stamp)

    def test_shared_clock_and_wave(self):
        for compact in [False, True]:
            days = valley.parse(fixture(370))
            root = ET.fromstring(valley.compose(days, "t", "night", compact))
            for n in root.iter():
                if "keyTimes" not in n.attrib:
                    continue
                times = list(map(float, n.get("keyTimes").split(";")))
                self.assertEqual(len(times), len(n.get("values").split(";")))
                self.assertTrue(all(j > i for i, j in pairwise(times)))
                self.assertEqual((times[0], times[-1]), (0, 1))
                self.assertEqual(n.get("repeatCount"), "indefinite")
            duration = float(root.get("data-period"))
            contact = float(root.get("data-contact"))
            drop = root.find('.//*[@data-droplet]/{*}animateTransform[@type="translate"]')
            self.assertAlmostEqual(float(drop.get("keyTimes").split(";")[-2]) * duration, contact, places=4)
            self.assertEqual(tuple(map(int, drop.get("values").split(";")[-2].split())), breeze.LANDING)
            for bed in root.findall('.//{*}g[@class="bed"]'):
                front = bed.find(".//{*}circle")
                x0, y0 = float(front.get("cx")), float(front.get("cy"))
                anim = front.find('{*}animate[@attributeName="r"]')
                times = [float(x) * duration for x in anim.get("keyTimes").split(";")]
                speed = float(anim.get("values").split(";")[2]) / (times[2] - times[1])
                self.assertAlmostEqual(times[1], contact, places=4)
                for plant in bed.findall("{*}g[@data-herb]"):
                    x, y = map(int, re.findall(r"\d+", plant.get("transform")))
                    self.assertAlmostEqual(
                        float(plant.get("data-regrow")),
                        contact + hypot(x - x0, y - 8 - y0) / speed,
                        delta=0.0006,
                    )

    def test_sword_clears_only_occupied_rows(self):
        for start in (date(2025, 12, 21), date(2027, 1, 2)):
            for length in (365, 370, 372):
                for mode in ("sparse", "empty", "full"):
                    days = valley.parse(fixture(length, mode, start))
                    cells, cols = valley.arrange(days)
                    for compact in [True, False]:
                        mid = (cols + 1) // 2 if compact else cols
                        ranges = [(0, mid), (mid, cols)] if compact else [(0, cols)]
                        pad = 38 if compact else 44
                        tops = [413, 615] if compact else [569]
                        tour = bamboo.plan(cells, ranges, pad, tops, pad * 2 + 20 * mid)
                        self.assertCountEqual(tour.cuts, [d.stamp for d in days if d.count])
                        occupied = {(col // mid, row) for (col, row), d in cells.items() if d.count}
                        self.assertEqual([(s.bed, s.row) for s in tour.passes], sorted(occupied))
                        if not occupied:
                            self.assertFalse(tour.passes)
                            continue
                        self.assertTrue(
                            tour.passes[-1].end < tour.rest < tour.contact < tour.focus < tour.period
                        )
                        for p, q in pairwise(tour.passes):
                            self.assertLess(p.end, q.start)
                            self.assertEqual(p.direction, -q.direction)
                        for leg in tour.passes:
                            self.assertTrue(leg.start < leg.entry < leg.cut < leg.end)
                            self.assertLess(leg.cut - leg.entry, 0.5)
                            self.assertEqual(leg.y, tops[leg.bed] + 20 * leg.row + 10)
                            for (col, row), day in cells.items():
                                if day.count and (col // mid, row) == (leg.bed, leg.row):
                                    self.assertEqual(tour.cuts[day.stamp], leg.cut)

    def test_ignore_empty_rows_between_occupied_rows(self):
        cal = fixture(mode="empty")
        for i in (0, 7, 21, 27, 369):
            cal["weeks"][i // 7]["contributionDays"][i % 7].update(
                contributionCount=1, contributionLevel=valley.LEVELS[1]
            )
        cal["totalContributions"] = 5
        for compact, expected in [(False, ["0-0", "0-5", "0-6"]), (True, ["0-0", "0-6", "1-5"])]:
            root = ET.fromstring(valley.compose(valley.parse(cal), "t", "night", compact))
            self.assertEqual([n.get("data-sweep") for n in root.findall(".//*[@data-sweep]")], expected)

    def test_rebuild_does_not_touch_readme(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root / "README.md"
            readme.write_text("纸上留白", encoding="utf-8")
            garden = root / "assets" / "valley"

            def checksums():
                return {p.name: sha256(p.read_bytes()).digest() for p in garden.glob("*.svg")}

            valley.build(fixture(), "2026-12-25 14:30", root)
            initial = checksums()
            self.assertEqual(len(initial), 16)
            valley.build(fixture(), "2026-12-25 14:30", root)
            self.assertEqual(checksums(), initial)
            with self.assertRaises(ValueError):
                valley.build(fixture(30), "bad", root)
            self.assertEqual(checksums(), initial)
            self.assertEqual(readme.read_text(encoding="utf-8"), "纸上留白")

    def test_calendar_uses_last_beijing_deadline(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            deadline = datetime(2027, 1, 1, 0, 17, tzinfo=timezone.utc)
            valley.build(fixture(), "2026-12-31 23:58", root)
            self.assertFalse(valley.calendar_due(deadline - timedelta(seconds=1), root))
            self.assertTrue(valley.calendar_due(deadline, root))
            self.assertTrue(valley.calendar_due(deadline + timedelta(hours=7), root))
            valley.build(fixture(), "2027-01-01 15:17", root)
            self.assertFalse(valley.calendar_due(deadline + timedelta(hours=7), root))
            self.assertFalse(valley.calendar_due(deadline + timedelta(hours=23), root))
            self.assertTrue(valley.calendar_due(deadline + timedelta(days=1), root))

    def test_failed_calendar_and_repeated_checks_never_touch_readme(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            doc = root / "README.md"
            before = (valley.ROOT / "README.md").read_bytes()
            doc.write_bytes(before)
            start = datetime(2026, 12, 26, 15, tzinfo=valley.BEIJING)
            self.assertTrue(valley.calendar_due(start, root))
            valley.build(fixture(), "2026-12-26 14:59", root)
            manifest = root / "assets" / "valley" / "snapshot.json"
            good = manifest.read_bytes()
            with self.assertRaises(ValueError):
                valley.build(fixture(2), "2026-12-26 15:00", root)
            self.assertEqual(manifest.read_bytes(), good)
            for hour in [15, 17, 19, 23]:
                self.assertFalse(valley.calendar_due(start.replace(hour=hour), root))
            self.assertEqual(doc.read_bytes(), before)

    def test_manifest_detects_corrupt_variants_and_normalizes_checkout_newlines(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            now = datetime(2027, 1, 1, 10, tzinfo=valley.BEIJING)
            valley.build(fixture(), "2027-01-01 09:00", root)
            garden = root / "assets" / "valley"
            catalog = json.loads((garden / "snapshot.json").read_text(encoding="utf-8"))
            self.assertEqual(len(catalog["files"]), 16)
            for file in garden.glob("*.svg"):
                self.assertEqual(sha256(file.read_bytes()).hexdigest(), catalog["files"][file.name])
            sample = garden / "dawn-mobile-still.svg"
            sample.write_bytes(sample.read_bytes().replace(b"\n", b"\r\n"))
            self.assertFalse(valley.calendar_due(now, root))
            sample.write_bytes(b"truncated")
            self.assertTrue(valley.calendar_due(now, root))
            (garden / "snapshot.json").write_text("{}", encoding="utf-8")
            self.assertTrue(valley.calendar_due(now, root))

    def test_picture_uses_stable_worker_links(self):
        document = (valley.ROOT / "README.md").read_text(encoding="utf-8")
        # 只有开头的山谷图段落是 XML 兼容的 HTML，图下的个人介绍使用 Markdown。
        header, end, body = document.partition("</p>")
        self.assertTrue(end, "山谷图段落缺少结束标签")
        self.assertNotIn("<picture", body)
        self.assertNotIn("prefers-color-scheme", document)
        picture = ET.fromstring(header + end)
        self.assertEqual(len(picture.findall("picture")), 1)
        self.assertEqual(len(picture.findall(".//img")), 1)
        self.assertFalse(picture.findall(".//a"))
        self.assertEqual(len(picture.findall(".//source")), 3)
        self.assertTrue(picture.find(".//img").get("alt", "").startswith(valley.TITLE))
        self.assertEqual("".join(picture.itertext()).strip(), "")
        for theme in valley.SCENES:
            self.check_picture(picture, theme)

    def check_picture(self, picture, theme):
        for compact in (False, True):
            for still in (False, True):
                with self.subTest(theme=theme, compact=compact, still=still):
                    expected = valley.filename(theme, compact, still)
                    choice = picture.find(".//img").get("src")
                    for item in picture.findall(".//source"):
                        media = item.get("media")
                        if (
                            ("max-width" not in media or compact)
                            and ("reduced-motion" not in media or still)
                        ):
                            choice = item.get("srcset")
                            break
                    self.assertEqual(choice, "https://valley.cwdong404-valley-preview.workers.dev/" + valley.filename("valley", compact, still))
                    svg = ET.parse(valley.ROOT / "assets" / "valley" / expected).getroot()
                    self.assertTrue(svg.findtext("{*}title").startswith(valley.TITLE))
                    self.assertIn(valley.SCENES[theme], svg.findtext("{*}title"))
                    self.assertTrue(svg.findtext("{*}desc").startswith(valley.TITLE))
                    background = svg.find("./{*}g/{*}g/{*}image")
                    self.assertEqual(background.get("{http://www.w3.org/1999/xlink}href"), valley.art(theme))
                    ink = svg.find('.//{*}mask[@id="brush"]/{*}image')
                    self.assertEqual(ink.get("{http://www.w3.org/1999/xlink}href"), valley.art("ink"))
                    self.assertEqual(bool(svg.findall(".//{*}animate")), not still)


if __name__ == "__main__":
    unittest.main()
