# NORA pilot acceptance test

- [ ] Two different users can open the same shared server URL on separate machines.
- [ ] Each user sees the same three MRI cases, but not the reference masks.
- [ ] Axial, coronal and sagittal FLAIR views are available.
- [ ] Reader A places two points on different slices and names them with distinct notes.
- [ ] Reader A saves, reloads and confirms both points and notes persist.
- [ ] Reader B opens the same case and cannot see Reader A's points in independent mode.
- [ ] Reader B creates a different point and saves; Reader A's work is unchanged.
- [ ] Both readers can record a negative case and mark a case complete.
- [ ] Progress survives logout/login.
- [ ] Admin can export reader ID, case ID, lesion ID, 3D coordinates and notes for all points (CSV plus native annotation files if required).
- [ ] Confirm exported coordinates against an identifiable voxel in the source image using its NIfTI affine; document units, axis convention and origin.
- [ ] Confirm notes are linked to individual markers rather than just the whole case.
- [ ] Reference masks can be opened separately by the administrator after reading.

Record actual results, NORA version/commit, configuration and any problems. All unchecked items are unverified.
