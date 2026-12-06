"""Fetch three public UPenn-GBM MRI cases for the Pages demo only."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen, Request

import nibabel as nib
import numpy as np

# Public mirror, pinned to the upload commit. Hashes are the published LFS SHA-256 IDs.
BASE = "https://huggingface.co/datasets/MedOtter/UPENN-GBM/resolve/20c76c694080a2bc56e96376db382b8c09c97f61"
CASES = {
    "UPENN-GBM-00042_11": {
        "T1": "9dad1c6a97556ec6c39ba31717340f90378e3ca06519792fd9da6de8f37e81ed",
        "T2": "7420707c868aa82557e5233c55768c9d7af8d9340ee29afccad9b0b4e4106b7f",
        "FLAIR": "5e41ae529b33e7451515f15a9febd3b4c0a108a1b219ce33bfcf556c846f38e0",
    },
    "UPENN-GBM-00091_11": {
        "T1": "a07c7dc3178dbdef4f4f7a13eac34adb4783526567198251a2d23b03e03bc09d",
        "T2": "95a09318731613788a9ea903a11ee8698b90fe038ff41662d3749365f90c383a",
        "FLAIR": "0e7dd8c5a589111d64ea1895f757e9c660ed577c31fe616d95ae0a0d717f96eb",
    },
    "UPENN-GBM-00151_11": {
        "T1": "8be35445d8815fd6a52f6d048c99439ae75a5292abfda5723b35418c1b6e57d9",
        "T2": "d8e2ae93b85c09a01f179b654f61c5b7ba486d85dd3c17ad10648b3aaec8b05e",
        "FLAIR": "e734fc4086a4a4401c8297cd29c198e7b2fa08e71676a324085edcaefbdc1138",
    },
}


def build(root=Path("dist/demo")):
    root.mkdir(parents=True, exist_ok=True)
    manifest = []
    for subject, sequences in CASES.items():
        folder = root / subject / "baseline"
        folder.mkdir(parents=True, exist_ok=True)
        reference = None
        for sequence, expected in sequences.items():
            url = f"{BASE}/images_structural/{subject}/{subject}_{sequence}.nii.gz"
            path = folder / f"{sequence}.nii.gz"
            with urlopen(Request(url, headers={"User-Agent": "MRI-reading-demo/1.0"}), timeout=120) as response:
                content = response.read(32 * 1024 * 1024 + 1)
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError(f"Checksum mismatch: {subject} {sequence}")
            path.write_bytes(content)
            img = nib.load(str(path))
            if len(img.shape) != 3 or not np.isfinite(img.affine).all():
                raise ValueError(f"Invalid MRI geometry: {path}")
            if img.header.get_xyzt_units()[0] not in ("mm", "unknown"):
                raise ValueError(f"Expected millimetre coordinates: {path}")
            if reference is None:
                reference = img
            elif img.shape != reference.shape or not np.allclose(img.affine, reference.affine, atol=1e-3, rtol=0):
                raise ValueError(f"Not on the T1 grid: {path}")
            print(f"{subject} {sequence}: {img.shape}, {len(content):,} bytes; checksum verified", flush=True)
        affine = reference.affine
        manifest.append({
            "id": subject,
            "sequences": list(sequences),
            "shape": list(reference.shape),
            "affine": affine.tolist(),
            "inverse": np.linalg.inv(affine).tolist(),
            "spacing": nib.affines.voxel_sizes(affine).tolist(),
        })
    (root / "cases.json").write_text(json.dumps(manifest), encoding="utf-8")


if __name__ == "__main__":
    build()
