"""离线检查数据完整性、纸舟轨迹、移动版与静态回退。"""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import re
from hashlib import sha256
from xml.etree import ElementTree as ET

import valley
import teacup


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

    def test_glaze_is_daily_and_lights_are_from_active_days(self):
        for mode in ('sparse', 'empty', 'full'):
            days = valley.parse(fixture(372, mode, date(2027, 1, 10)))
            for night in (False, True):
                for mobile in (False, True):
                    for still in (False, True):
                        svg = valley.compose(days, '2027-12-28 08:17', night, mobile, still)
                        doc = ET.fromstring(svg)
                        self.assertEqual('<animate' in svg, not still)
                        self.assertNotRegex(svg, r'<(?:a |script|foreignObject|iframe)|\son\w+=')
                        self.assertTrue(all(h.startswith('data:image/webp;base64,')
                                            for h in re.findall('href="([^"]+)"', svg)))
                        self.assertIn('2027-12-28 08:17', svg)
                        active = [i for i, d in enumerate(days) if d.count]
                        self.assertIn(f'{sum(d.count for d in days)} 次贡献', svg)
                        self.assertIn(f'{len(active)} 个活跃日', svg)
                        cells = [(el.get('data-day'), int(el.get('data-count')), int(el.get('data-level')))
                                 for el in doc.findall('.//*[@data-day]')]
                        self.assertEqual(cells, [(str(d.stamp), d.count, d.level) for d in days])
                        self.assertEqual([int(el.get('data-light')) for el in doc.findall('.//*[@data-light]')],
                                         [] if still else active)
                        self.assertEqual('data-action="leap"' in svg, not still)
                        if still:
                            continue
                        for el in doc.iter():
                            if 'keyTimes' not in el.attrib:
                                continue
                            times = list(map(float, el.get('keyTimes').split(';')))
                            self.assertEqual((times[0], times[-1]), (0, 1))
                            self.assertTrue(all(x < y for x, y in zip(times, times[1:])))
                            self.assertEqual(len(times), len(el.get('values').split(';')))

    def test_moving_window_preserves_both_banks(self):
        self.assertEqual((teacup.BANKS[1] - teacup.BANKS[0]).days - 1, 100)
        for shift in (-173, -100, 0, 1, 33, 95, 96, 188, 370, 730):
            for size in (365, 366, 370, 371, 372):
                for historical in (False, True):
                    start = teacup.FIRST + timedelta(days=shift)
                    days = valley.parse(fixture(size, 'full', start))
                    if historical:
                        days = [valley.Day(d.stamp, 0, 0) if teacup.BANKS[0] < d.stamp < teacup.BANKS[1]
                                else d for d in days]
                    banks = teacup.banks_in(days)
                    pos = [teacup.light_position(i, size, banks) for i, d in enumerate(days) if d.count]
                    self.assertEqual(sorted(set(pos)), pos)
                    self.assertTrue(all(0 <= p <= teacup.LEFT or teacup.RIGHT <= p <= teacup.SPAN for p in pos))
                    if shift == 0 and size == 370 and historical:
                        self.assertEqual(banks, (95, 196))
                        self.assertEqual(pos, [i for i, d in enumerate(days) if d.count])
                    if shift > 95 or not historical:
                        self.assertIsNone(banks)

    def test_paper_boat_never_moves_backwards(self):
        doc = ET.fromstring(teacup.boat(False))
        animation = doc.find('{*}animateTransform')
        times = [float(t)*40 for t in animation.get('keyTimes').split(';')]
        self.assertAlmostEqual(times[2] - times[1], (5.22-4.72)/5, places=4)
        positions = [float(v.split()[0]) for v in animation.get('values').split(';')]
        self.assertTrue(all(x <= y for x, y in zip(positions, positions[1:])))

    def test_rebuild_does_not_touch_readme(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            readme = root/'README.md'
            readme.write_text('纸上留白',encoding='utf-8')
            garden = root/'assets'/'teacup'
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
                    self.assertEqual(choice, './assets/teacup/'+expected)
                    svg = ET.parse(valley.ROOT/choice).getroot()
                    self.assertTrue(svg.findtext('{*}title'))
                    self.assertEqual(bool(svg.findall('.//{*}animate')),not still)


if __name__ == '__main__':
    unittest.main()
