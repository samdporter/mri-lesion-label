# Before inviting clinicians

- [ ] Two non-admin readers can connect over VPN to the same approved HTTPS URL.
- [ ] T1 loads automatically; registered T2/FLAIR are available if present, and a T1-only case works.
- [ ] The clinician view presents a simple point-and-note workflow without unnecessary controls; missing sequences do not block progress.
- [ ] Place a point on one sequence and verify its anatomical location on the others.
- [ ] Create two lesions with distinct notes. Save, log out and reopen; both persist.
- [ ] Reader B cannot see or change reader A's points, including through other project views and direct URLs/API requests.
- [ ] Neither reader can retrieve model masks or restricted reference files via the UI, URLs, API or filesystem. Model storage is not mounted into the clinician service.
- [ ] A case with zero lesions can be completed and distinguished from an unread case.
- [ ] Administrator exports reader ID, case ID, each point and its note, and case completion; check a known voxel against its T1 affine and document coordinate convention.
- [ ] Restart service and verify saved annotations and reading progress survive; verify backup and restore.

Record NORA version, configuration and pass/fail. All items are unverified until run against the actual service. Do not invite clinicians before passing the relevant checks.
