import hashlib
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image
from wmd.gemma_judge import FACTS,PROMPT
from wmd.gemma_presentation import STILL_PROMPT,final_guard

class PresentationTests(unittest.TestCase):
    def image(self,root,value):
        path=Path(root)/'temporary.png';Image.fromarray(np.full((224,224,3),value,np.uint8)).save(path)
        digest=hashlib.sha256(path.read_bytes()).hexdigest();path.rename(Path(root)/(digest+'.png'))
        return {'file':digest+'.png','sha256':digest}

    def test_missing_black_and_complete_endpoints(self):
        with tempfile.TemporaryDirectory() as root:
            real=self.image(root,64);black=self.image(root,0)
            views=[[real]*8 for _ in range(3)]
            self.assertFalse(final_guard(views,root)['blocked'])
            for final in (black,None,{'file':'a'*64+'.png','sha256':'a'*64}):
                changed=[v.copy() for v in views];changed[1][-1]=final
                g=final_guard(changed,root);self.assertTrue(g['blocked']);self.assertFalse(g['model_invoked'])
                self.assertTrue(all(g['answer'][f]=='unclear' for f in FACTS))
            # Earlier black frames alone must not block a complete final view.
            self.assertFalse(final_guard([[black]*7+[real] for _ in range(3)],root)['blocked'])

    def test_corrupt_endpoint_is_invalid_not_model_answer(self):
        with tempfile.TemporaryDirectory() as root:
            d=self.image(root,64);(Path(root)/d['file']).write_bytes(b'corrupt')
            with self.assertRaises(ValueError):final_guard([[d]*8 for _ in range(3)],root)

    def test_questions_unchanged(self):
        self.assertEqual(STILL_PROMPT[STILL_PROMPT.index('Answer three questions'):],
                         PROMPT[PROMPT.index('Answer three questions'):])

if __name__=='__main__':unittest.main()
