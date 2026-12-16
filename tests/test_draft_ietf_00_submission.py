"""Check that the SIDROPS WG -00 is the adopted individual -03 under a new name."""
import difflib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tools import render_draft_submission as renderer

ROOT = Path(__file__).resolve().parents[1]
DOCNAME = 'draft-ietf-sidrops-pqc-rpki-00'


class DraftIetf00SubmissionTest(unittest.TestCase):
    def setUp(self):
        self.source = renderer.read_source('ietf-00')
        self.adopted = renderer.read_source('03')
        self.xml = ET.parse(ROOT / f'ietf/submission/{DOCNAME}.xml').getroot()

    def test_source_and_generated_xml_are_in_sync(self):
        old_name = renderer.DOCNAME
        try:
            renderer.DOCNAME = DOCNAME
            rebuilt = renderer.build_xml(*renderer.split_source(self.source))
            ET.indent(rebuilt)
            self.assertEqual(ET.tostring(rebuilt), ET.tostring(self.xml))
        finally:
            renderer.DOCNAME = old_name

    def test_only_name_date_and_change_log_differ_from_adopted_03(self):
        changed = [
            line for line in difflib.unified_diff(
                self.adopted.splitlines(), self.source.splitlines(), lineterm='', n=0)
            if line[:1] in '+-' and not line.startswith(('+++', '---'))
        ]
        removed = [line[1:] for line in changed if line.startswith('-')]
        added = [line[1:] for line in changed if line.startswith('+')]
        self.assertIn('docname: draft-yoshikawa-sidrops-pqc-rpki-03', removed)
        self.assertIn('docname: draft-ietf-sidrops-pqc-rpki-00', added)
        self.assertIn('date: 2026-11-01', removed)
        self.assertIn('date: 2026-12-16', added)
        self.assertIn('submissiontype: IETF', added)
        new_meta = renderer.split_source(self.source)[0]
        old_meta = renderer.split_source(self.adopted)[0]
        self.assertEqual({k for k in new_meta.keys() | old_meta.keys() if new_meta.get(k) != old_meta.get(k)},
                         {'docname', 'date', 'submissiontype', 'consensus'})
        self.assertEqual(renderer.split_source(self.source)[1], renderer.split_source(self.adopted)[1])
        body = lambda text: text.split('--- abstract', 1)[1].split('# Changes from', 1)[0]
        tail = lambda text: text.split('# Acknowledgements', 1)[1]
        self.assertEqual(body(self.source), body(self.adopted))
        self.assertEqual(tail(self.source), tail(self.adopted))

    def test_front_matter(self):
        self.assertEqual(self.xml.get('docName'), DOCNAME)
        self.assertEqual(self.xml.find('front/seriesInfo').get('value'), DOCNAME)
        self.assertEqual(self.xml.get('category'), 'info')
        self.assertEqual(self.xml.get('submissionType'), 'IETF')
        self.assertEqual(self.xml.get('consensus'), 'true')
        self.assertEqual(self.xml.findtext('front/workgroup'), 'SIDROPS')
        self.assertEqual(self.xml.find('front/date').attrib, {'year': '2026', 'month': 'December', 'day': '16'})
        self.assertEqual(len(self.xml.findall('front/author')), 2)

    def test_change_log_names_the_replaced_draft(self):
        names = [s.findtext('name') for s in self.xml.findall('.//section')]
        self.assertIn('Changes from draft-yoshikawa-sidrops-pqc-rpki-03', names)
        self.assertNotIn('Changes from -02', names)

    def test_evidence_reference_still_points_to_adopted_snapshot(self):
        references = {r.get('anchor'): r for r in self.xml.findall('.//reference')}
        self.assertEqual(references['pqc-rpki-lab'].get('target'),
                         'https://github.com/marokiki/pqc-rpki-lab/releases/tag/draft-yoshikawa-sidrops-pqc-rpki-03')


if __name__ == '__main__':
    unittest.main()
