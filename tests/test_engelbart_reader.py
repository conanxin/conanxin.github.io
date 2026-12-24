"""《增强人类智力》阅读版的内容完整性回归：段落、英文对照、锚点与来源边界。"""
import json
import re
import unittest
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / 'projects/augmenting-human-intellect-cn'


class EngelbartReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (BASE / 'index.html').read_text(encoding='utf-8')
        data = (BASE / 'data.js').read_text(encoding='utf-8')
        cls.english = json.loads(re.search(r'AHI_EN=(\{.*?\});\n', data, re.S).group(1))
        cls.terms = json.loads(re.search(r'AHI_TERMS=(\{.*?\});', data, re.S).group(1))
        cls.ids = re.findall(r'\sid="([^"]+)"', cls.html)

    def test_every_paragraph_has_english(self):
        shown = re.findall(r'class="ahi-g" id="p-([^"]+)"', self.html)
        self.assertEqual(len(shown), 375)
        self.assertEqual(shown, list(self.english))
        self.assertTrue(all(''.join(v).strip() for v in self.english.values()))

    def test_ids_unique_and_anchors_resolve(self):
        self.assertEqual([k for k, n in Counter(self.ids).items() if n > 1], [])
        targets = set(re.findall(r'href="#([^"]+)"', self.html))
        self.assertEqual(sorted(targets - set(self.ids)), [])

    def test_terms_and_images_exist(self):
        used = set(re.findall(r'class="ahi-term" data-t="(\w+)"', self.html))
        self.assertEqual(sorted(used - set(self.terms)), [])
        for name in re.findall(r'<img src="([^"]+)"', self.html):
            self.assertTrue((BASE / name).is_file(), name)

    def test_source_boundary(self):
        self.assertIn('这一节是转述，不是译文', self.html)
        self.assertFalse([k for k in self.english if k.startswith('3a5')])
        self.assertNotIn('notion.com', self.html)

    def test_known_transcription_errors_stay_fixed(self):
        text = json.dumps(self.english, ensure_ascii=False)
        self.assertIn('gives a little intuitive substantiation', text)
        for wrong in ('interna1', 'bssic', 'exhiliarating', 'expressionc'):
            self.assertNotIn(wrong, text)

    def test_manipulate_has_one_translation(self):
        body = re.sub('原先译作“操纵”', '', self.html)
        self.assertEqual(re.findall('操纵(?!杆)', body), [])
        self.assertIn('操纵杆', self.html)

    def test_layered_reading_covers_the_whole_report(self):
        groups = re.findall(r'<div class="ahi-g" id="p-(\w+)"[^>]*>(.*?)</div>', self.html, re.S)
        for name, inner in groups:
            gist = re.search(r'<button type="button" class="ahi-gist" aria-expanded="false" hidden>([^<]+)</button>', inner)
            if gist:
                self.assertLessEqual(len(gist.group(1)), 60, name)
            else:  # 短段直接显示译文
                text = re.sub(r'<button type="button" class="ahi-id".*?</button>|<[^>]+>', '', inner, flags=re.S)
                self.assertLessEqual(len(text.strip()), 90, name)
        # 无脚本时大意保持隐藏，译文照常显示
        self.assertNotRegex(self.html, r'class="ahi-g (layered|open)')

    def test_thirteen_sessions_partition_the_text(self):
        heads = [int(n) for n in re.findall(r'<div class="ahi-ses" id="ses-\d+" data-s="(\d+)"', self.html)]
        recaps = [int(n) for n in re.findall(r'<div class="ahi-recap" data-s="(\d+)"', self.html)]
        self.assertEqual(sorted(heads), list(range(1, 14)))
        self.assertEqual(heads, recaps)
        order = [int(n) for n in re.findall(r'<section data-s="(\d+)"', self.html)]
        runs = [n for i, n in enumerate(order) if i == 0 or order[i - 1] != n]
        self.assertEqual(runs, heads)
        self.assertEqual(self.html.count('由本页撰写，不是原文'), 13)

    def test_parts_are_named_consistently(self):
        body = re.sub(r'“第II节”“第二章”', '', self.html)
        self.assertEqual(re.findall('第[一二三四五六IV]+[章节]|本章', body), [])

    def test_recall_prompts_have_answers_without_script(self):
        recaps = dict(re.findall(r'id="recap-(\d+)">(.*?)</ol>', self.html, re.S))
        self.assertEqual(len(recaps), 13)
        for number in re.findall(r'data-recall="(\d+)"', self.html):
            self.assertEqual(recaps[number].split('<ol>')[1].count('<li>'), 3)
        self.assertNotIn('<ol hidden', self.html)
        self.assertEqual(self.html.count('class="ahi-think"'), 13)
        self.assertEqual(self.html.count('data-recall='), 12)
        self.assertEqual(self.html.count('<dt>'), 5)


if __name__ == '__main__':
    unittest.main()
