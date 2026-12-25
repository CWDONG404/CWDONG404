"""离线核对日历、剑尖落点、收草与复生、移动分畦和静态回退。"""

import re
import unittest
from datetime import date, timedelta
from hashlib import sha256
from itertools import pairwise
from math import hypot, isfinite, radians, sin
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
        self.assertEqual(len(bamboo.SPRITE), 13)
        self.assertEqual({len(row) for row in bamboo.SPRITE}, {51})
        self.assertEqual(bamboo.SPRITE[6][-1], "W")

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
        # 从实际输出的 SVG 反解时间和位置。每次命中必须对应本畦的格心。
        period = float(root.get("data-period"))
        impact = float(root.get("data-contact"))
        rest = float(root.get("data-return"))
        motion = sword.find('./{*}animateTransform[@type="translate"]')
        times = [period * float(x) for x in motion.get("keyTimes").split(";")]
        frames = [tuple(map(float, p.split())) for p in motion.get("values").split(";")]
        self.assertEqual(len(frames), len(times))
        self.assertLess(rest, impact)
        self.assertLess(impact, period)
        seen = set()
        for bed in beds:
            tx, ty = map(int, re.findall(r"-?\d+", bed.get("transform")))
            for plant in bed.findall("{*}g[@data-herb]"):
                cut = float(plant.get("data-cut"))
                grow = float(plant.get("data-regrow"))
                local_x, local_y = map(int, re.findall(r"\d+", plant.get("transform")))
                self.assertLess(cut + 0.105, rest)
                self.assertLess(impact, grow)
                self.assertLess(grow + 0.92, period)
                j = min(range(len(times)), key=lambda i, cut=cut: abs(times[i] - cut))
                self.assertAlmostEqual(times[j], cut, delta=0.0006)
                self.assertNotIn(j, seen)
                seen.add(j)
                self.assertEqual(frames[j], (local_x + tx, local_y + ty - 8))
                opacity = plant.find('.//*[@data-stem]/{*}animate[@attributeName="opacity"]')
                stops = [period * float(t) for t in opacity.get("keyTimes").split(";")]
                self.assertEqual(opacity.get("values"), "1;1;0;0;1;1")
                self.assertAlmostEqual(stops[1], cut, delta=0.0006)
                self.assertAlmostEqual(stops[3], grow, delta=0.0006)
                self.assertLess(stops[2], impact)
        self.assertEqual(len(seen), len(root.findall(".//*[@data-herb]")))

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

    def test_route_never_misses_or_repeats_a_day(self):
        for start in (date(2025, 12, 21), date(2027, 1, 2)):
            for length in (365, 370, 372):
                for mode in ("sparse", "empty", "full"):
                    days = valley.parse(fixture(length, mode, start))
                    active = [d.stamp for d in days if d.count]
                    cells, cols = valley.arrange(days)
                    for compact in [True, False]:
                        mid = (cols + 1) // 2 if compact else cols
                        ranges = [(0, mid), (mid, cols)] if compact else [(0, cols)]
                        pad = 38 if compact else 44
                        tops = [0, 202]
                        tour = bamboo.plan(cells, ranges, pad, tops, pad * 2 + 20 * mid)
                        self.assertCountEqual(tour.cuts.keys(), active)
                        if not active:
                            self.assertFalse(tour.passes)
                            continue
                        self.assertEqual(max(tour.cuts, key=tour.cuts.get), active[-1])
                        columns = {d.stamp: col for (col, row), d in cells.items()}
                        seq = [columns[day] for day in tour.cuts]
                        self.assertEqual(sorted(seq), seq)
                        self.assertEqual(len(tour.cuts), len(set(tour.cuts.values())))
                        self.assertTrue(
                            tour.passes[-1].end < tour.rest < tour.contact < tour.focus < tour.period
                        )
                        self.assertTrue(all(p.end < q.start for p, q in pairwise(tour.passes)))
                        for leg in tour.passes:
                            top = 202 if leg.frames[0][2] >= 202 else 0
                            for p, q in pairwise(leg.frames):
                                self.assertLess(p[0], q[0])
                                self.assertLessEqual(p[1], q[1] + 0.0001)
                                self.assertLessEqual(abs(q[3] - p[3]) / (q[0] - p[0]), 345.01)
                                self.assertTrue(all(isfinite(n) for n in p))
                                y = p[2] - top
                                handle = y - 99 * sin(radians(p[3])) * p[4]
                                self.assertTrue(0 <= y <= 140 and 0 <= handle <= 140)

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
            self.assertEqual(len(initial), 8)
            valley.build(fixture(), "2026-12-25 14:30", root)
            self.assertEqual(checksums(), initial)
            with self.assertRaises(ValueError):
                valley.build(fixture(30), "bad", root)
            self.assertEqual(checksums(), initial)
            self.assertEqual(readme.read_text(encoding="utf-8"), "纸上留白")

    def test_picture_has_all_themes_and_no_outbound_links(self):
        document = (valley.ROOT / "README.md").read_text(encoding="utf-8")
        picture = ET.fromstring(document)
        self.assertEqual(len(picture.findall("picture")), 1)
        self.assertEqual(len(picture.findall(".//img")), 1)
        self.assertFalse(picture.findall(".//a"))
        self.assertTrue(picture.find(".//img").get("alt"))
        self.assertEqual("".join(picture.itertext()).strip(), "")
        for compact in (False, True):
            for still in (False, True):
                for dark in (False, True):
                    expected = valley.filename("night" if dark else "dawn", compact, still)
                    choice = picture.find(".//img").get("src")
                    for item in picture.findall(".//source"):
                        media = item.get("media")
                        if (
                            ("max-width" not in media or compact)
                            and ("reduced-motion" not in media or still)
                            and ("color-scheme" not in media or dark)
                        ):
                            choice = item.get("srcset")
                            break
                    self.assertEqual(choice, "./assets/valley/" + expected)
                    svg = ET.parse(valley.ROOT / choice).getroot()
                    self.assertTrue(svg.findtext("{*}title"))
                    self.assertEqual(bool(svg.findall(".//{*}animate")), not still)


if __name__ == "__main__":
    unittest.main()
