import gzip
import tempfile
import unittest
import zipfile
from pathlib import Path
from prepare_data import prepare

class TestPrepare(unittest.TestCase):
    def test_split(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / 'source.zip'
            with zipfile.ZipFile(archive, 'w') as z:
                for p in [1, 2, 3]:
                    for seq in ['T1', 'T2', 'Flair']:
                        for mask in ['', 'LesionSeg-']:
                            z.writestr(f'Patient-{p}/{p}-{mask}{seq}.nii', f'{p}-{mask}{seq}')
                z.writestr('metadata.xlsx', 'not copied')
            prepare(archive, root/'out', [1, 3])
            self.assertEqual(len(list((root/'out').rglob('*.nii.gz'))), 12)
            self.assertEqual(gzip.open(root/'out/reader/MS003/baseline/FLAIR.nii.gz').read(), b'3-Flair')
            self.assertEqual(gzip.open(root/'out/reference/MS003/baseline/FLAIR_lesion_mask.nii.gz').read(), b'3-LesionSeg-Flair')
            self.assertFalse((root/'out/reader/MS002').exists())
            self.assertFalse(list((root/'out').rglob('*.xlsx')))

if __name__ == '__main__': unittest.main()
