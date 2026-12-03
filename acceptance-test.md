# Pre-launch checks

Use synthetic data first, then approved real MRI.

- Two accounts can connect via the internal HTTPS URL over VPN.
- T1, optional registered sequences and a T1-only case work; crosshair stays at the same physical position when switching sequences.
- Click a known voxel in each plane; confirm its saved world-mm coordinate using the T1 NIfTI affine. Reopen the case and select the saved point; its marker and note agree with the original location. Check an oblique and non-RAS input as well.
- Reader B cannot see or edit reader A's points through the UI or API. Logged-out requests cannot retrieve images or annotations. Model masks are outside the service account's access.
- Mark a negative case complete; it is distinguishable from an unread case. Verify progress and notes persist after restart, and exported JSON contains the correct reader, case, coordinates and completion.
- Verify two browser tabs cannot silently overwrite each other, HTTPS and backup/restore work, and the service account has read-only MRI permissions.

Run backend tests: `python -m unittest discover`. Verify dependency installation and browser behaviour separately. NIfTI spatial units marked unknown are assumed mm; verify upstream. Geometry checks do not establish anatomical registration. The app assumes each reader assesses all cases; there is no assignment or randomisation system. No patient-identifiable data should be committed.
