"""离线检查数据完整性、路线、移动版分段与静态回退。"""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import re
from hashlib import sha256
from xml.etree import ElementTree as ET

import valley


def fixture(length=370, mode='sparse', first=date(2025,12,21)):
    rows = []
    for i in range(length):
        level = 0
        if mode == 'full' or (mode == 'sparse' and (i % 9 == 0 or i in (2,4,6,9,16,17,length-1))):
            level = 1 + (i % 4)
        rows.append({'date': (first+timedelta(days=i)).isoformat(), 'contributionCount':level,
                     'contributionLevel':valley.LEVELS[level]})
    return {'totalContributions':sum(d['contributionCount'] for d in rows),
            'weeks':[{'contributionDays':rows[i:i+7]} for i in range(0,length,7)]}


class ValleyTests(unittest.TestCase):
    def test_each_active_date_is_visited(self):
        for mode in ('sparse','empty','full'):
            for n in (365,366,370,371,372):
                days = valley.parse(fixture(n,mode))
                cells, cols = valley.arrange(days)
                path = valley.route(cells,cols)
                self.assertEqual(len(path),len(set(path)))
                self.assertTrue(all(x2 >= x1 and (x2 == x1 or y2 == y1)
                                    for (x1,y1),(x2,y2) in zip(path,path[1:])))
                self.assertTrue({p for p,d in cells.items() if d.count} <= set(path))
                self.assertTrue(all(0 <= y < 7 for x,y in path))
                self.assertTrue(all(0 <= x < cols for x,y in cells))

    def test_rejects_partial_or_corrupt_snapshots(self):
        for key,value in [('date','2025-12-22'),('contributionLevel','INVALID'),
                          ('contributionCount',-5),('contributionCount',0)]:
            m = fixture()
            m['weeks'][0]['contributionDays'][0][key] = value
            with self.assertRaises(ValueError):
                valley.parse(m)
        with self.assertRaises(ValueError):
            valley.parse(fixture(360))
        m = fixture()
        m['totalContributions'] += 1
        with self.assertRaises(ValueError):
            valley.parse(m)

    def test_visible_days_and_herbs(self):
        for mode in ('empty', 'sparse', 'full'):
            days = valley.parse(fixture(372, mode))
            cells, _ = valley.arrange(days)
            expected = {xy:d.level for xy,d in cells.items() if d.count}
            for theme in valley.PAL:
                for compact in (False, True):
                    for still in (False, True):
                        with self.subTest(mode=mode, theme=theme, mobile=compact, still=still):
                            svg = valley.compose(days,'2026-12-27 12:34',theme,compact,still)
                            doc = ET.fromstring(svg)
                            self.assertEqual('animation' in svg,not still)
                            self.assertEqual('@keyframes' in svg,not still)
                            self.assertIn(f'{sum(d.count for d in days)} 次贡献',svg)
                            self.assertIn(f'{len(expected)} 个活跃日',svg)
                            self.assertIn('2026-12-27 12:34',svg)
                            self.assertNotIn('<script',svg)
                            self.assertNotIn('foreignObject',svg)
                            for link in re.findall(r'href="([^"]+)"',svg):
                                self.assertTrue(link.startswith(('data:image/webp;base64,','#leaf')))
                            beds = doc.findall('.//{*}svg[@class="bed"]')
                            self.assertEqual(len(beds),2 if compact else 1)
                            squares, herbs = set(), {}
                            for bed in beds:
                                left,_,width,_ = map(int,bed.get('viewBox').split())
                                for r in bed.findall('{*}rect'):
                                    x,y = int(r.get('x')), int(r.get('y'))
                                    self.assertTrue(left <= x < left+width and 0 <= y < 140)
                                    cell = (x//20,y//20)
                                    self.assertNotIn(cell,squares)
                                    squares.add(cell)
                                for herb in bed.findall('{*}use'):
                                    x,y = int(herb.get('x')), int(herb.get('y'))
                                    self.assertTrue(left <= x < left+width and 0 <= y < 140)
                                    cell = x//20,y//20
                                    self.assertNotIn(cell,herbs)
                                    level=int(herb.get('{http://www.w3.org/1999/xlink}href')[-1])
                                    herbs[cell]=level
                                    self.assertEqual(herb.get('fill'),valley.PAL[theme][2+level])
                            self.assertEqual(squares,set(cells))
                            self.assertEqual(herbs,expected)

    def test_rebuild_does_not_touch_readme(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root/'README.md'
            readme.write_text('纸上留白',encoding='utf-8')
            garden = root/'assets'/'valley'
            def checksums():
                return {p.name:sha256(p.read_bytes()).digest() for p in garden.glob('*.svg')}
            valley.build(fixture(), '2026-12-25 14:30',root)
            initial=checksums()
            self.assertEqual(len(initial),8)
            valley.build(fixture(), '2026-12-25 14:30',root)
            self.assertEqual(checksums(),initial)
            with self.assertRaises(ValueError):
                valley.build(fixture(30),'bad',root)
            self.assertEqual(checksums(),initial)
            self.assertEqual(readme.read_text(encoding='utf-8'),'纸上留白')

    def test_picture_has_all_themes_and_no_outbound_links(self):
        document = (valley.ROOT/'README.md').read_text(encoding='utf-8')
        picture = ET.fromstring(document)
        self.assertEqual(len(picture.findall('picture')),1)
        self.assertEqual(len(picture.findall('.//img')),1)
        self.assertFalse(picture.findall('.//a'))
        self.assertTrue(picture.find('.//img').get('alt'))
        self.assertEqual(''.join(picture.itertext()).strip(),'')
        for compact in (False, True):
            for still in (False, True):
                for dark in (False,True):
                    expected = valley.filename('night' if dark else 'dawn',compact,still)
                    choice = picture.find('.//img').get('src')
                    for item in picture.findall('.//source'):
                        media = item.get('media')
                        if (('max-width' not in media or compact)
                            and ('reduced-motion' not in media or still)
                            and ('color-scheme' not in media or dark)):
                            choice=item.get('srcset')
                            break
                    self.assertEqual(choice, './assets/valley/'+expected)
                    svg = ET.parse(valley.ROOT/choice).getroot()
                    self.assertTrue(svg.findtext('{*}title'))
                    self.assertEqual('@keyframes' in svg.findtext('.//{*}style',''),not still)


if __name__ == '__main__':
    unittest.main()
