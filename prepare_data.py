#!/usr/bin/env python3
"""Extract selected public MRI cases and keep expert masks separate."""
import argparse
import gzip
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

def prepare(archive: Path, output: Path, patients: list[int], t1_only=False) -> None:
    if len(set(patients)) != len(patients) or any(not 1 <= p <= 60 for p in patients):
        raise ValueError('Select unique patient IDs from 1 to 60.')
    with zipfile.ZipFile(archive) as z:
        index = {}
        pattern = re.compile(r'^(\d+)-(LesionSeg-)?(T1|T2|FLAIR)\.nii(?:\.gz)?$', re.I)
        for entry in z.infolist():
            m = pattern.fullmatch(PurePosixPath(entry.filename).name)
            if m and not entry.is_dir():
                key = (int(m[1]), bool(m[2]), m[3].upper())
                if key in index:
                    raise ValueError(f'Duplicate source file for {key}')
                index[key] = entry
        sequences = ('T1',) if t1_only else ('FLAIR','T1','T2')
        keys = [(p, mask, seq) for p in patients for mask in (False, True) for seq in sequences]
        missing = [key for key in keys if key not in index]
        if missing:
            raise ValueError(f'Archive missing expected files: {missing}')
        for p, mask, seq in keys:
            dest = output / ('reference' if mask else 'reader') / f'MS{p:03d}' / 'baseline' / f'{seq}{"_lesion_mask" if mask else ""}.nii.gz'
            dest.parent.mkdir(parents=True, exist_ok=True)
            entry = index[p, mask, seq]
            with z.open(entry) as src:
                if entry.filename.lower().endswith('.gz'):
                    with dest.open('wb') as f: shutil.copyfileobj(src, f)
                else:
                    with gzip.open(dest, 'wb') as f: shutil.copyfileobj(src, f)
            print(dest)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--patients', type=int, nargs='+', default=[1,2,3])
    parser.add_argument('--output', type=Path, default=Path(__file__).resolve().parent / 'data')
    parser.add_argument('--t1-only', action='store_true', help='Extract only the T1 image and corresponding reference mask')
    args = parser.parse_args()
    prepare(args.archive, args.output, args.patients, args.t1_only)
