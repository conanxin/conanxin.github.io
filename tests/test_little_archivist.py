"""The Little Archivist: Chinese interface, and a day that really goes from waking to sleeping.

Until December 2026 the automatic cycle never reached sleep: "idle" appears three times in the
sequence and every visit was taken for the first one."""
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import shutil
import subprocess
import unittest

FOLDER = Path(__file__).resolve().parents[1] / 'projects/automata-little-archivist'
CHINESE = re.compile('[\u4e00-\u9fff]')
# Names of materials, formats and tools stay as they are.
TERMS = re.compile(r'The Little Archivist|stl/cam_a_breathing_v0_1/|assets/models/?|conanxin\.github\.io|automata|AI agent|GitHub|JavaScript|Three\.js|WebGL|STL|F12|v0\.\d', re.I)


class Visible(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip, self.texts = 0, []

    def handle_starttag(self, tag, attrs):
        self.skip += tag in {'script', 'style'}
        self.texts += [v for k, v in attrs if k in {'aria-label', 'title', 'alt', 'placeholder'} and v]

    def handle_endtag(self, tag):
        self.skip -= tag in {'script', 'style'}

    def handle_data(self, data):
        if not self.skip:
            self.texts.append(data)


class LittleArchivistTests(unittest.TestCase):
    def test_pages_are_in_chinese(self):
        for page in [FOLDER / 'index.html', *sorted(FOLDER.glob('v0_*/index.html'))]:
            html = page.read_text(encoding='utf-8')
            self.assertIn('<html lang="zh-CN">', html, page)
            parser = Visible()
            parser.feed(html)
            english = [t.strip() for t in parser.texts if re.search('[A-Za-z]{3}', TERMS.sub('', t))]
            self.assertEqual(english, [], page)

    def test_part_and_state_texts_are_in_chinese(self):
        files = [*FOLDER.glob('v0_*/models/parts_config.json'), *FOLDER.glob('v0_*/states_config.json')]
        self.assertEqual(len(files), 10)
        for file in files:
            data = json.loads(file.read_text(encoding='utf-8'))
            for item in data if isinstance(data, list) else data['states']:
                for key in ('label', 'role', 'description', 'artifact_role', 'motion_note', 'material_hint', 'visual_note', 'narrative_note'):
                    if item.get(key):
                        self.assertRegex(item[key], CHINESE, f'{file}: {item["id"]}.{key}')

    @unittest.skipUnless(shutil.which('node'), 'needs node')
    def test_the_day_visits_every_state_without_jumps(self):
        script = '''
          import { readFileSync } from 'node:fs';
          const { createLife } = await import(process.argv[1]);
          const life = createLife(JSON.parse(readFileSync(process.argv[2], 'utf8')));
          const at = t => { const p = life.poseAt(t), l = life.lightAt(t); return [life.breathAt(t).lift * 10, p.lean, p.head + life.readingAt(t).scan, p.roll, l.lamp * 10, l.window]; };
          const step = 1 / 30, states = [];
          let jump = 0, before = at(0);
          for (let t = 0; t <= life.length + 5; t += step) {
            const now = at(t), state = life.segmentAt(t).state.id;
            jump = Math.max(jump, ...now.map((v, i) => Math.abs(v - before[i])));
            if (t < life.length && states.at(-1) !== state) states.push(state);
            before = now;
          }
          console.log(JSON.stringify({ length: life.length, states, jump, firstPage: life.pages[0].start }));
        '''
        folder = FOLDER / 'v0_7'
        done = subprocess.run(['node', '--input-type=module', '-e', script, (folder / 'life.js').as_uri(), str(folder / 'states_config.json')],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        day = json.loads(done.stdout)
        sequence = json.loads((folder / 'states_config.json').read_text(encoding='utf-8'))['auto_cycle_sequence']
        # The same order as the project's sequence, but starting at dawn; its last and first "idle" are one.
        dawn = sequence.index('awake')
        self.assertEqual(day['states'], sequence[dawn:-1] + sequence[:dawn])
        self.assertLess(day['firstPage'], 60, 'a visitor should see a page turn within the first minute')
        self.assertTrue(480 <= day['length'] <= 720, 'one day takes about ten minutes')
        self.assertLess(day['jump'], 0.7, 'degrees, tenths of a millimetre or light may not jump between two frames')


if __name__ == '__main__':
    unittest.main()
