"""Read-only preflight for the SGE NORA reading dataset."""
import argparse
from pathlib import Path

import nibabel as nib
import numpy as np


def geometry(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing regular image: {path}")
    img = nib.load(str(path))
    affine = img.affine
    if len(img.shape) != 3 or not np.isfinite(affine).all() or np.linalg.matrix_rank(affine[:3, :3]) != 3:
        raise ValueError(f"Invalid 3D image geometry: {path}")
    return img.shape, affine


def same_grid(path, reference):
    shape, affine = geometry(path)
    if shape != reference[0] or not np.allclose(affine, reference[1], rtol=0, atol=1e-3):
        raise ValueError(f"Not on T1 grid: {path}")


def validate(reader_root, model_root=None):
    reader_root = Path(reader_root).resolve(strict=True)
    if model_root is not None:
        model_root = Path(model_root).resolve(strict=True)
        if reader_root == model_root or reader_root in model_root.parents or model_root in reader_root.parents:
            raise ValueError("Reader and model roots must be separate, non-nested directories.")
    cases = sorted(reader_root.iterdir())
    if not cases:
        raise ValueError("No reader cases found.")
    for case in cases:
        if not case.is_dir() or case.is_symlink():
            raise ValueError(f"Unexpected reader entry: {case}")
        study = case / "baseline"
        if not study.is_dir() or study.is_symlink() or set(case.iterdir()) != {study}:
            raise ValueError(f"Expected exactly one baseline directory: {case}")
        files = {p.name for p in study.iterdir()}
        allowed = {"T1.nii.gz", "T2.nii.gz", "FLAIR.nii.gz"}
        if "T1.nii.gz" not in files or not files <= allowed:
            raise ValueError(f"Missing T1 or unexpected reader files: {study}")
        ref = geometry(study / "T1.nii.gz")
        for name in sorted(files - {"T1.nii.gz"}):
            same_grid(study / name, ref)
        if model_root is not None:
            same_grid(model_root / case.name / "baseline" / "model_seg.nii.gz", ref)
        print(f"{case.name}: OK ({', '.join(sorted(files))})")
    print(f"Validated {len(cases)} cases. Geometry only; registration and permissions require separate checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reader_root", type=Path)
    parser.add_argument("--model-root", type=Path)
    args = parser.parse_args()
    validate(args.reader_root, args.model_root)
