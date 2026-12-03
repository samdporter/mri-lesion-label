"""Generate three small synthetic MRI-like cases and hidden lesion masks."""
from pathlib import Path
import numpy as np
import nibabel as nib

ROOT = Path(__file__).resolve().parent / "data"
SHAPE = (80,96,72)
AFFINE = np.diag([2.,2.,2.,1.])
AFFINE[:3,3] = -np.array(SHAPE)


def make():
    rng = np.random.default_rng(73)
    x,y,z = np.indices(SHAPE,dtype=np.float32)
    brain = ((x-40)/31)**2+((y-48)/40)**2+((z-36)/30)**2
    wm = ((x-40)/24)**2+((y-48)/31)**2+((z-36)/24)**2
    ventricles = (((x-34)/5)**2+((y-48)/13)**2+((z-36)/9)**2<1) | (((x-46)/5)**2+((y-48)/13)**2+((z-36)/9)**2<1)
    for i,centres in enumerate([[(27,41,40),(52,58,29)],[(48,36,44)],[]],1):
        mask = np.zeros(SHAPE,dtype=bool)
        for a,b,c in centres:
            mask |= ((x-a)**2+(y-b)**2+(z-c)**2)<=3**2
        case=f"DEMO{i:03d}"
        reader=ROOT/"reader"/case/"baseline"
        reference=ROOT/"reference"/case/"baseline"
        if reader.exists() or reference.exists():
            raise FileExistsError(f"Demo case already exists: {case}")
        reader.mkdir(parents=True)
        reference.mkdir(parents=True)
        for seq,gm,white,csf,lesion in [("T1",80,115,25,45),("T2",95,70,145,180),("FLAIR",90,65,15,180)]:
            if i==3 and seq!="T1" or i==2 and seq=="T2":
                continue
            img=np.where(brain<1,gm,0).astype(np.float32)
            img[wm<1]=white
            img[ventricles]=csf
            img[mask]=lesion
            img += rng.normal(0,2,SHAPE).astype(np.float32)*(brain<1)
            nii=nib.Nifti1Image(img,AFFINE);nii.header.set_xyzt_units("mm")
            nib.save(nii,reader/f"{seq}.nii.gz")
        nii=nib.Nifti1Image(mask.astype(np.uint8),AFFINE);nii.header.set_xyzt_units("mm")
        nib.save(nii,reference/"model_seg.nii.gz")
    print("Created 3 synthetic cases: full sequences, partial sequences, T1 only; masks in data/reference.")


if __name__=="__main__":
    make()
