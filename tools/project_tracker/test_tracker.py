import copy
import unittest
from update_tracker import load, check, patch_readme, markdown, summarize, START, END

class TrackerTests(unittest.TestCase):
    def setUp(self): self.cfg=load()
    def test_baseline(self):
        self.assertEqual(len(self.cfg['datasets']),10)
        self.assertEqual(len(self.cfg['steps']),12)
        # Counts should derive from manifest, not be fixed to initial snapshot.
        _,_,_,metrics=summarize(self.cfg)
        self.assertEqual(metrics[1][1:],(10,10))
    def test_readme_idempotent_and_preserved(self):
        original='# Project\n\nDescription\n\n## Core principles\n\nText\n'
        block=markdown(self.cfg,'docs/project_tracker/')
        a=patch_readme(original,block)
        self.assertEqual(a,patch_readme(a,block))
        self.assertEqual(a.split(START)[0], '# Project\n\nDescription\n\n')
        self.assertEqual(a.split(END)[1],'\n\n## Core principles\n\nText\n')
        self.assertEqual(a.count(START),1)
    def test_existing_block_update(self):
        original='Before\n'+START+'\nold\n'+END+'\nAfter\n'
        self.assertEqual(patch_readme(original,'new'), 'Before\n'+START+'\nnew\n'+END+'\nAfter\n')
    def test_bad_markers(self):
        for original in [START,END,END+'\n'+START,START+'\n'+START+'\n'+END]:
            with self.assertRaises(ValueError): patch_readme(original,'new')
    def test_invalid_status_and_missing_receipt(self):
        for status,evidence in [('made_up','x'),('completed','')]:
            c=copy.deepcopy(self.cfg); c['datasets'][0]['pxenrich']={'status':status,'evidence':evidence}
            with self.assertRaises(ValueError): check(c)
    def test_failed_validation_is_outcome_not_success(self):
        c=copy.deepcopy(self.cfg)
        for row in c['datasets']:
            for field in ('bigbio_validation','hamlet_validation'): row[field]={'status':'unverified','evidence':''}
        c['datasets'][0]['hamlet_validation']={'status':'fail','evidence':'test receipt'}
        _,_,_,m=summarize(check(c))
        self.assertEqual(m[3][1:],(1,20))
    def test_duplicate_dataset_rejected(self):
        c=copy.deepcopy(self.cfg); c['datasets'][1]['accession']=c['datasets'][0]['accession']
        with self.assertRaises(ValueError): check(c)

if __name__=='__main__': unittest.main()
