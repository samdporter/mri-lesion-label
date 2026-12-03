import tempfile
import unittest
from pathlib import Path

import nibabel as nib
import numpy as np

from validate_data import validate


class TestValidation(unittest.TestCase):
    def test_required_optional_and_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            readers, models = root / "reader", root / "model"
            def write(path, affine=None):
                path.parent.mkdir(parents=True, exist_ok=True)
                nib.save(nib.Nifti1Image(np.zeros((3, 4, 5), dtype=np.uint8),
                                        np.eye(4) if affine is None else affine), path)
            for case in ("A", "B"):
                write(readers / case / "baseline/T1.nii.gz")
                write(models / case / "baseline/model_seg.nii.gz")
            write(readers / "A/baseline/T2.nii.gz")
            validate(readers, models)
            extra = readers / "A/baseline/model_seg.nii.gz"
            write(extra)
            with self.assertRaises(ValueError):
                validate(readers, models)
            extra.unlink()
            affine = np.eye(4)
            affine[0, 3] = 5
            write(readers / "A/baseline/T2.nii.gz", affine)
            with self.assertRaises(ValueError):
                validate(readers, models)
            (readers / "A/baseline/T2.nii.gz").unlink()
            (readers / "B/baseline/T1.nii.gz").unlink()
            with self.assertRaises(ValueError):
                validate(readers, models)
            with self.assertRaises(ValueError):
                validate(readers, readers)


if __name__ == "__main__":
    unittest.main()
