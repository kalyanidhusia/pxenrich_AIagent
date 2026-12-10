"""Synthetic format tests only. These accessions are placeholders, not research labels."""
import tempfile
from pathlib import Path
import unittest
from validate_eligibility_submission import HEADER, validate


class FormatTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.assigned = Path(self.tmp.name) / 'R01_shared_assigned.tsv'
        self.submitted = Path(self.tmp.name) / 'R01_shared.tsv'
        self.acc = 'PXD000000'
        self.header = '\t'.join(HEADER) + '\n'
        self.assigned.write_text(self.header + '\t'.join([self.acc, '', '', '', '', 'R01', '']) + '\n')
        self.row = [self.acc, 'confirmed_breast_cancer', 'yes', '',
                    'Material: synthetic | Source: synthetic test | Location: fixture | Evidence: summary: synthetic | Reason: PXD000000 synthetic | Accessed: 2026-12-10',
                    'R01', '2026-12-10']

    def check(self, rows):
        self.submitted.write_text(self.header + ''.join('\t'.join(r) + '\n' for r in rows))
        return validate(self.submitted, self.assigned, 'R01')[0]

    def test_valid(self):
        self.assertEqual(self.check([self.row]), [])

    def test_unresolved_valid(self):
        self.row[1:4] = ['uncertain', 'unresolved', 'conflicting_evidence']
        self.assertEqual(self.check([self.row]), [])

    def test_unavailable_valid(self):
        self.row[1:4] = ['source_unavailable', 'unresolved', 'source_unavailable']
        self.assertEqual(self.check([self.row]), [])

    def test_invalid_combination(self):
        self.row[2] = 'no'
        self.assertTrue(self.check([self.row]))

    def test_duplicate(self):
        self.assertTrue(any('duplicate' in e for e in self.check([self.row, self.row])))

    def test_missing(self):
        self.assertTrue(any('missing assigned' in e for e in self.check([])))

    def test_wrong_accession(self):
        self.row[0] = 'PXD000001'
        self.assertTrue(any('unassigned' in e for e in self.check([self.row])))

    def test_wrong_reviewer(self):
        self.row[5] = 'R02'
        self.assertTrue(self.check([self.row]))

    def test_invalid_date(self):
        self.row[6] = '2027-02-30'
        self.assertTrue(self.check([self.row]))

    def test_invalid_evidence(self):
        self.row[4] = 'breast cancer dataset'
        self.assertTrue(self.check([self.row]))

    def test_multisource(self):
        self.row[4] += ' || ' + self.row[4]
        self.assertEqual(self.check([self.row]), [])

    def test_spreadsheet_quoted_cell(self):
        self.row[4] = '"' + self.row[4] + '"'
        self.assertTrue(any('double quotation marks' in e for e in self.check([self.row])))

    def test_tab_inside_cell(self):
        self.row[4] += '\textra'
        self.assertTrue(self.check([self.row]))


if __name__ == '__main__':
    unittest.main()
