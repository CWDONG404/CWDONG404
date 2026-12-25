"""离线检查数据完整性、路线、移动版分段与静态回退。"""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree as ET

import station


def fixture(length=370, mode='sparse', first=date(2025,12,21)):
    rows = []
    for i in range(length):
        level = 0
        if mode == 'full' or (mode == 'sparse' and (i % 9 == 0 or i in (2,4,6,9,16,17,length-1))):
            level = 1 + (i % 4)
        rows.append({'date': (first+timedelta(days=i)).isoformat(), 'contributionCount':level,
                     'contributionLevel':station.LEVELS[level]})
    return {'totalContributions':sum(d['contributionCount'] for d in rows),
            'weeks':[{'contributionDays':rows[i:i+7]} for i in range(0,length,7)]}


class StationTests(unittest.TestCase):
    def test_each_active_date_is_visited(self):
        for mode in ('sparse','empty','full'):
            for n in (365,366,370,371,372):
                days = station.parse(fixture(n,mode))
                cells, cols = station.arrange(days)
                path = station.route(cells,cols)
                self.assertEqual(len(path),len(set(path)))
                self.assertTrue(all(x2 >= x1 and (x2 == x1 or y2 == y1)
                                    for (x1,y1),(x2,y2) in zip(path,path[1:])))
                self.assertTrue({p for p,d in cells.items() if d.count} <= set(path))
                self.assertTrue(all(0 <= y < 7 for x,y in path))
                self.assertTrue(all(0 <= x < cols for x,y in cells))

    def test_exact_day_colors_and_layout(self):
        for mode in ('sparse','empty','full'):
            days = station.parse(fixture(372,mode))
            cells, cols = station.arrange(days)
            for mobile in (False,True):
                for still in (False,True):
                    svg = station.compose(days,mobile,still)
                    self.assertEqual('@keyframes' in svg, not still)
                    self.assertEqual('animation' in svg, not still)
                    self.assertNotIn('<script',svg)
                    self.assertNotIn('href=',svg)
                    self.assertNotIn('nan',svg.lower())
                    root = ET.fromstring(svg)
                    windows = root.findall('{*}svg')
                    self.assertEqual(len(windows), 2 if mobile else 1)
                    found = {}
                    for window in windows:
                        left,_,width,_ = map(int,window.get('viewBox').split())
                        for r in window.findall('{*}rect'):
                            self.assertTrue(left <= int(r.get('x')) < left + width)
                            key = (int(r.get('x'))//20,int(r.get('y'))//20)
                            self.assertNotIn(key,found)
                            found[key] = r.get('fill')
                    self.assertEqual(found, {k:station.COLORS[d.level] for k,d in cells.items()})
                    self.assertIn(f'{sum(d.count for d in days)} 次贡献', svg)
                    self.assertIn(f'{sum(bool(d.count) for d in days)} 个活跃日',svg)

    def test_rejects_partial_or_corrupt_snapshots(self):
        for key,value in [('date','2025-12-22'),('contributionLevel','INVALID'),
                          ('contributionCount',-5),('contributionCount',0)]:
            m = fixture()
            m['weeks'][0]['contributionDays'][0][key] = value
            with self.assertRaises(ValueError):
                station.parse(m)
        with self.assertRaises(ValueError):
            station.parse(fixture(360))
        m = fixture()
        m['totalContributions'] += 1
        with self.assertRaises(ValueError):
            station.parse(m)

    def test_timestamp_is_unique_and_reruns_are_stable(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            assets = root / 'assets' / 'station'
            assets.mkdir(parents=True)
            readme = root / 'README.md'
            marker = '<!-- snake-updated -->old<!-- /snake-updated -->'
            for value in ('missing',marker+marker, marker+'<!-- snake-updated -->'):
                readme.write_text(value,encoding='utf-8')
                with self.assertRaises(ValueError):
                    station.build(fixture(),'new',root)
                self.assertEqual(list(assets.iterdir()),[])
                self.assertEqual(readme.read_text('utf-8'),value)
            readme.write_text(marker,encoding='utf-8')
            station.build(fixture(),'new',root)
            self.assertEqual(readme.read_text('utf-8'),marker.replace('old','new'))
            files = {p:p.read_bytes() for p in assets.iterdir()}
            self.assertEqual(len(files),4)
            station.build(fixture(),'new',root)
            self.assertEqual(files,{p:p.read_bytes() for p in assets.iterdir()})

    def test_one_picture_for_every_link_and_fallback(self):
        import re
        document = (station.ROOT/'README.md').read_text('utf-8')
        files = re.findall(r'(?:srcset|src)="\./(assets/station/[^"]+)"',document)
        self.assertEqual(len(set(files)),14)
        for name in files:
            root = ET.parse(station.ROOT/name).getroot()
            self.assertEqual(root.tag,'{http://www.w3.org/2000/svg}svg')
            self.assertTrue(root.findtext('{*}title'))
            if 'still' in name:
                self.assertNotIn('animation',root.findtext('.//{*}style',''))
        self.assertEqual(document.count('<!-- snake-updated -->'),1)
        self.assertEqual(document.count('<!-- /snake-updated -->'),1)


if __name__ == '__main__':
    unittest.main()
