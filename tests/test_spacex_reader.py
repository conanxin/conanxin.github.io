"""SpaceX long read: notes in the order of the original, no leftovers of the conversion, pictures with a size."""
import html
from pathlib import Path
import re
import struct
import unittest

FOLDER = Path(__file__).resolve().parents[1] / 'projects/wbw-spacex-mars-cn'
PAGE = (FOLDER / 'index.html').read_text(encoding='utf-8')
ARTICLE = PAGE[PAGE.index('id="article"'):PAGE.index('id="article-footnotes"')]
NOTES = PAGE[PAGE.index('id="article-footnotes"'):]
NOTES = NOTES[:NOTES.index('</section>')]


def text(markup):
    return html.unescape(re.sub(r'<[^>]+>', '', markup))


def original_references():
    """(page, n = remark / c = source, number) in the order of the English article"""
    found = []
    for page in range(1, 6):
        markup = (FOLDER / f'source/original/page-{page}.html').read_text(encoding='utf-8', errors='replace')
        found += [(page, 'c' if two else 'n', int(number)) for two, number in
                  re.findall(r'<a href="#footnote(2?)-(\d+)-3902" id="note2?-\d+-3902"', markup)]
    return found


class NotesTests(unittest.TestCase):
    def test_every_reference_of_the_original_is_there_in_order(self):
        refs = [(int(p), kind, int(n)) for p, kind, n in re.findall(r'<sup class="footnote-ref [^"]*" id="ref-p(\d)-([nc])(\d+)">', ARTICLE)]
        self.assertEqual(len(refs), 166)
        self.assertEqual(refs, original_references())

    def test_reference_and_note_belong_together(self):
        for page, kind, number in original_references():
            key = f'p{page}-{kind}{number}'
            style = 'footnote-ref-fun' if kind == 'n' else 'footnote-ref-source'
            self.assertRegex(ARTICLE, rf'<sup class="footnote-ref {style}" id="ref-{key}"><a href="#note-{key}" aria-label="[^"]+ {number}">{number}</a></sup>')
            self.assertEqual(NOTES.count(f'<li id="note-{key}" class="footnote-item">'), 1, key)
            self.assertEqual(NOTES.count(f'href="#ref-{key}"'), 1, key)

    def test_the_number_shown_is_the_place_in_the_list(self):
        lists = re.findall(r'<ol class="footnote-list[^"]*">(.*?)</ol>', NOTES, re.S)
        self.assertEqual(len(lists), 10)
        for items in lists:
            numbers = [int(n) for n in re.findall(r'<li id="note-p\d-[nc](\d+)"', items)]
            self.assertEqual(numbers, list(range(1, len(numbers) + 1)))


class PageTests(unittest.TestCase):
    def test_no_leftovers_of_the_conversion(self):
        for part in (ARTICLE, NOTES):
            shown = text(part)
            for leftover in ('*', 'Tweet', '页码：', 'pinterest', '](', '-3902'):
                self.assertNotIn(leftover, shown)

    def test_links_inside_the_page_have_a_target(self):
        ids = re.findall(r'\bid="([^"]+)"', PAGE)
        self.assertEqual(len(ids), len(set(ids)), 'an id is used twice')
        self.assertEqual(set(re.findall(r'href="#([^"]+)"', PAGE)) - set(ids), set())

    def test_links_are_whole(self):
        # Addresses with brackets were cut at the first ")", and the rest was left in the text.
        for address in re.findall(r'href="([^"]+)"', PAGE):
            self.assertEqual(address.count('('), address.count(')'), address)
        self.assertNotRegex(text(ARTICLE), r'\.(?:jpe?g|png|gif|svg|html?)\)')

    def test_pictures_are_not_inside_paragraphs(self):
        # A browser takes <p><a><figure> apart and leaves an empty link behind that still takes a Tab stop.
        self.assertNotRegex(ARTICLE, r'<p>[^\n]*<figure')
        self.assertNotIn('</figure></a>', ARTICLE)

    def test_the_script_finds_the_elements_it_uses(self):
        script = (FOLDER / 'app.js').read_text(encoding='utf-8')
        for name in set(re.findall(r"\$\('#([\w-]+)'\)", script)):
            self.assertIn(f'id="{name}"', PAGE, name)
        self.assertRegex(PAGE, r'<article id="article" class="[^"]*\barticle\b(?!-)', 'the article styles need this class')

    def test_pictures_have_a_size_and_a_description(self):
        pictures = re.findall(r'<img [^>]+>', ARTICLE)
        self.assertEqual(len(pictures), 142)
        for picture in pictures:
            # Without a size the text moves while pictures load, and links end in the wrong place.
            width, height = map(int, re.search(r' width="(\d+)" height="(\d+)"', picture).groups())
            self.assertGreater(width * height, 0)
            self.assertRegex(re.search(r'alt="([^"]*)"', picture)[1], '[\u4e00-\u9fff]', picture)
            data = (FOLDER / re.search(r'src="([^"]+)"', picture)[1]).read_bytes()[:30]
            if data[12:16] == b'VP8X':
                real = [int.from_bytes(data[k:k + 3], 'little') + 1 for k in (24, 27)]
            elif data[12:16] == b'VP8 ':
                real = [n & 0x3fff for n in struct.unpack('<HH', data[26:30])]
            else:
                continue
            self.assertAlmostEqual((width / height) / (real[0] / real[1]), 1, delta=.02, msg=picture)


if __name__ == '__main__':
    unittest.main()
