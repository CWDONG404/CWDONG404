"""离线核对日历、整行横扫与复生、移动分畦和静态回退。"""

import re
import unittest
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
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
        m = fixture()
        m["totalContributions"] += 1
        with self.assertRaises(ValueError):
            valley.parse(m)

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

    def test_beijing_time_boundaries_and_utc_rollover(self):
        # UTC 前一天 21 点就是北京时间次日清晨 5 点。与机器本地时区无关。
        for stamp, expected in [
            ("2026-12-31T20:59:59Z", "night"),
            ("2026-12-31T21:00:00Z", "dawn"),
            ("2027-01-01T07:59:59+08:00", "dawn"),
            ("2027-01-01T00:00:00Z", "day"),
            ("2027-01-01T08:59:59Z", "day"),
            ("2027-01-01T09:00:00Z", "dusk"),
            ("2027-01-01T10:59:59Z", "dusk"),
            ("2027-01-01T11:00:00Z", "night"),
            ("2027-01-01T15:59:59Z", "night"),
            ("2027-01-01T16:00:00Z", "night"),
        ]:
            moment = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            with self.subTest(stamp=stamp):
                self.assertEqual(valley.scene_at(moment), expected)
                self.assertEqual(valley.scene_at(moment.astimezone(timezone(timedelta(hours=-5)))), expected)
        with self.assertRaises(ValueError):
            valley.scene_at(datetime(2027, 1, 1, 12))

    def test_switch_preserves_text_and_matches_all_displays(self):
        document = (valley.ROOT / "README.md").read_text(encoding="utf-8")
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root / "README.md"
            garden = root / "assets" / "valley"
            garden.mkdir(parents=True)
            for item in (valley.ROOT / "assets" / "valley").glob("*.svg"):
                (garden / item.name).touch()
            readme.write_text(document, encoding="utf-8")
            self.check_picture(document, Path(ET.fromstring(document).find(".//img").get("src")).stem)
            for hour, expected in [(5, "dawn"), (8, "day"), (17, "dusk"), (19, "night"), (0, "night")]:
                moment = datetime(2027, 1, 1, hour, tzinfo=valley.BEIJING)
                self.assertEqual(valley.switch_scene(moment, root), expected)
                updated = readme.read_bytes()
                self.check_picture(updated.decode(), expected)
                self.assertEqual(valley.switch_scene(moment + timedelta(minutes=7), root), expected)
                self.assertEqual(readme.read_bytes(), updated)
            # 画卷之外的文本与原有换行符不能因切换而变化。
            protected = b"<!-- example -->\r\n" + updated + b"\r\nend"
            readme.write_bytes(protected)
            valley.switch_scene(moment.replace(hour=8), root)
            self.assertEqual(readme.read_bytes(), protected.replace(b"/valley/night", b"/valley/day"))

    def test_calendar_due_uses_last_beijing_deadline(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            garden = root / "assets" / "valley"
            garden.mkdir(parents=True)
            day = garden / "day.svg"
            days = valley.parse(fixture())
            day.write_text(valley.compose(days, "2026-12-31 23:57", "day"), encoding="utf-8")
            deadline = datetime(2027, 1, 1, 0, 17, tzinfo=timezone.utc)
            self.assertFalse(valley.calendar_due(deadline - timedelta(seconds=1), root))
            self.assertTrue(valley.calendar_due(deadline, root))
            self.assertTrue(valley.calendar_due(deadline + timedelta(hours=4), root))
            day.write_text(valley.compose(days, "2027-01-01 08:17", "day"), encoding="utf-8")
            self.assertFalse(valley.calendar_due(deadline, root))
            self.assertFalse(valley.calendar_due(deadline + timedelta(hours=23), root))
            self.assertTrue(valley.calendar_due(deadline + timedelta(days=1), root))

    def test_delayed_jobs_catch_up_without_replaying_or_writing_on_probe(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root / "README.md"
            readme.write_bytes((valley.ROOT / "README.md").read_bytes())
            valley.build(fixture(), "2026-12-25 23:57", root)
            start = datetime(2026, 12, 26, tzinfo=valley.BEIJING)
            valley.switch_scene(start, root)
            previous = readme.read_bytes()
            self.assertEqual(valley.pending_updates(start, root), (False, False))
            self.assertEqual(valley.pending_updates(start.replace(hour=5, minute=7), root), (True, False))
            # 模拟错过清晨的全部任务且日历刷新也没有触发。
            late = start.replace(hour=8, minute=54)
            self.assertEqual(valley.pending_updates(late, root), (True, True))
            self.assertEqual(readme.read_bytes(), previous)
            self.assertEqual(valley.switch_scene(late, root), "day")
            self.assertEqual(valley.pending_updates(late, root), (True, True))
            valley.build(fixture(), "2026-12-26 08:54", root)
            self.assertEqual(valley.pending_updates(late, root), (False, False))
            for hour in (17, 19):
                now = start.replace(hour=hour, minute=37)
                self.assertEqual(valley.pending_updates(now, root), (True, False))
                valley.switch_scene(now, root)
                self.assertEqual(valley.pending_updates(now, root), (False, False))

    def test_switch_rejects_incomplete_inputs_without_writing(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root / "README.md"
            data = (valley.ROOT / "README.md").read_bytes()
            moment = datetime(2026, 12, 25, 12, tzinfo=valley.BEIJING)
            for broken in (data * 2, data.replace(b"-mobile-still.svg", b"-still.svg"), b"no picture"):
                readme.write_bytes(broken)
                with self.assertRaises(ValueError):
                    valley.switch_scene(moment, root)
                self.assertEqual(readme.read_bytes(), broken)
            readme.write_bytes(data)
            with self.assertRaises(FileNotFoundError):
                valley.switch_scene(moment, root)
            self.assertEqual(readme.read_bytes(), data)

    def check_picture(self, document, theme):
        self.assertNotIn("prefers-color-scheme", document)
        picture = ET.fromstring(document)
        self.assertEqual(len(picture.findall("picture")), 1)
        self.assertEqual(len(picture.findall(".//img")), 1)
        self.assertFalse(picture.findall(".//a"))
        self.assertTrue(picture.find(".//img").get("alt", "").startswith(valley.TITLE))
        self.assertEqual("".join(picture.itertext()).strip(), "")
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
                    self.assertEqual(choice, "./assets/valley/" + expected)
                    svg = ET.parse(valley.ROOT / choice).getroot()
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
