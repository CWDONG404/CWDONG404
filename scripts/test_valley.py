"""离线核对日历、发芽时机、翼羽几何、响应式分段与静态回退。"""

import re
import unittest
from collections import Counter
from datetime import date, timedelta
from hashlib import sha256
from itertools import pairwise
from math import hypot, isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

import breeze
import sword_crane as crane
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

    def test_visible_days_herbs_and_swords(self):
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
                            swords = root.findall(".//*[@data-blade]")
                            self.assertEqual(len(swords), 0 if still else 72)
                            if not still:
                                actual = {n.get("data-blade"): int(n.get("data-gold")) for n in swords}
                                self.assertEqual(
                                    actual, {str(d.stamp): int(bool(d.count)) for d in days[-72:]}
                                )
                                for el in swords:
                                    variants = [
                                        k.get("{http://www.w3.org/1999/xlink}href")
                                        for k in el.findall(".//{*}use")
                                    ]
                                    self.assertEqual(len(variants), 2)
                                    self.assertTrue(
                                        all(
                                            v.endswith("-warm" if actual[el.get("data-blade")] else "-cold")
                                            for v in variants
                                        )
                                    )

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
                sparks = root.findall(".//*[@data-messenger]")
                self.assertEqual(len(labels), int(stamp is not None))
                self.assertEqual(len(sparks), len(labels))
                if stamp:
                    self.assertEqual(labels[0].get("data-focus"), stamp)
                    self.assertEqual(labels[0].get("data-value"), "15")
                    self.assertIn(stamp.replace("-", "."), "".join(labels[0].itertext()))
                    self.assertEqual(sparks[0].get("data-messenger"), stamp)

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
            for bed in root.findall('.//{*}g[@class="bed"]'):
                front = bed.find(".//{*}circle")
                x0, y0 = float(front.get("cx")), float(front.get("cy"))
                anim = front.find('{*}animate[@attributeName="r"]')
                times = [float(x) * breeze.SEASON for x in anim.get("keyTimes").split(";")]
                speed = float(anim.get("values").split(";")[2]) / (times[2] - times[1])
                self.assertAlmostEqual(times[1], breeze.CONTACT, places=4)
                for plant in bed.findall("{*}g[@data-herb]"):
                    x, y = map(int, re.findall(r"\d+", plant.get("transform")))
                    folded = plant.find('.//{*}animateTransform[@type="scale"]')
                    t = float(folded.get("keyTimes").split(";")[3]) * breeze.SEASON
                    self.assertAlmostEqual(t, times[1] + hypot(x - x0, y - 8 - y0) / speed, places=3)

    def test_feather_motion_and_clearance(self):
        poses = [crane.OPEN + (crane.FOLD - crane.OPEN) * j / 56 for j in range(57)]
        wings = Counter()
        for index in range(72):
            side = -1 if index < 36 else 1
            k = index % 36
            wings[side] += 1
            frames = crane.blade_frames(index * 29 % 72, side, k, poses)
            self.assertTrue(all(f[0] < g[0] for f, g in pairwise(frames)))
            for t, (x, y), angle, (sx, sy) in frames:
                self.assertTrue(all(isfinite(n) for n in (x, y, angle, t, sx, sy)))
                self.assertTrue(sx > 0 and sy > 0 and 267 < x < 1853 and 0 < y < 810)
            for t in poses:
                for x, y in crane.pinion(t, side, k):
                    self.assertTrue(267 < x < 1853 and 250 < y < 769)
                    if x < 700:
                        self.assertGreater(y, 360, "须给横幅署名留白")
                    if x < 883:
                        self.assertGreater(y, 320, "须给移动版署名留白")
        self.assertEqual(wings, {-1: 36, 1: 36})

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
