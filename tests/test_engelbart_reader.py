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


if __name__ == '__main__':
    unittest.main()
