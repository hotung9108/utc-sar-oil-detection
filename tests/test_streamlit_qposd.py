import io
import json
import unittest
import zipfile

import numpy as np
from PIL import Image

from scripts import streamlit_qposd as qposd


class QposdWebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.number = qposd.samples()[0]
        cls.result = qposd.run_sample(cls.number)

    def test_real_inference_matches_frozen_test_and_export(self):
        evaluation = qposd.assess_sample(self.result)
        saved = json.loads((qposd.ROOT / 'results/qposd/evaluation.json').read_text())
        row = next(r for r in saved['images'] if r['number'] == self.number)
        self.assertEqual(evaluation['metrics'], row['numpy'])
        self.assertFalse(self.result['metadata']['ground_truth_used_for_inference'])
        with zipfile.ZipFile(io.BytesIO(qposd.export_zip(self.result, evaluation))) as archive:
            classes = np.asarray(Image.open(io.BytesIO(archive.read('classes.png'))))
            np.testing.assert_array_equal(classes, self.result['prediction'])
            self.assertTrue(set(np.unique(classes)).issubset({0, 1, 2}))


if __name__ == '__main__':
    unittest.main()
