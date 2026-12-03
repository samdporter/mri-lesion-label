# MRI lesion reading with NORA

One internal URL, individual clinicians, native NORA. No custom viewer, AI inference or additional application.

## 1. Start NORA

Use an approved persistent Linux host on the SGE network with access to the shared filesystem. Do not run the web service as an ordinary scheduled job or on a login node without permission. Ask infrastructure to provide an internal HTTPS URL accessible over VPN and persistent storage for NORA's database and annotations.

With Git, Docker, jq and authorised access to NORA's upstream source:

```bash
git clone https://github.com/samdporter/nora-mri-test.git
cd nora-mri-test
bash install-nora.sh
cd nora
./dpxcontrol docker build
./dpxcontrol start
./dpxcontrol status
```

Review conf/main.conf before building. The documented initial local URL is http://localhost:81. Change the upstream default credentials before network access. Use NORA's own accounts or institutional LDAP; no shared clinician account. No PACS or SGE processing integration is required for reading precomputed NIfTI files.

[Official installation](https://reisertm.github.io/noradoc/chapters/installation-and-administration/nora-inside-a-docker.html)

## 2. Prepare data on SGE

Use separate access-controlled directories (these paths are examples, not actual institutional paths):

```
/shared/mri-reader/
  CASE001/baseline/T1.nii.gz
  CASE001/baseline/T2.nii.gz       # optional
  CASE001/baseline/FLAIR.nii.gz    # optional
  CASE002/baseline/T1.nii.gz
/restricted/mri-model/
  CASE001/baseline/model_seg.nii.gz
  CASE002/baseline/model_seg.nii.gz
```

T1 is the reference space. For simplicity, resample already registered optional sequences to the T1 voxel grid upstream if needed. Model masks must also be on that grid (nearest-neighbour resampling if needed). Geometry checks do not prove anatomical registration. Use pseudonymous case IDs.

The model directory must not be imported, mounted into the clinician-serving container, or accessible to reader accounts. Keep reader annotations in NORA's persistent storage. The MRI input is read-only to clinicians.

Optional preflight (run as a researcher with access to both directories):

```bash
python3 -m pip install -r requirements.txt
python3 validate_data.py /shared/mri-reader --model-root /restricted/mri-model
```

The validator checks required T1, allowed image filenames, finite invertible affines, common grid and one model mask per case. It does not register images, verify access permissions or modify any files.

### Small public-data pilot

Download https://data.mendeley.com/datasets/8bctsm8jz7/1 and run `python3 prepare_data.py /path/to/archive.zip`. This extracts three subjects to data/reader and expert masks to data/reference. These masks are NOT model predictions. Source sequences are not assumed registered: for a simple initial T1-only trial import only the T1 files. For multimodal testing register/resample the other sequences first; do not import mismatched grids. No MRI data are committed.

Data: Ali M Muslim (2022), Brain MRI Dataset of Multiple Sclerosis with Consensus Manual Lesion Segmentation and Patient Meta Information, [Mendeley Data V1](https://doi.org/10.17632/8bctsm8jz7.1), CC BY 4.0. Selected, renamed and gzip-compressed without voxel changes.

## 3. Configure NORA once (administrator)

1. Create one clinician project and import only the approved reader images (one subject/study per case). Keep the model files completely outside the NORA reader project.
2. Create individual reader accounts and assign only this project and reading.
3. Open the Reading Tool (R) and create one independent, blinded reading. Use the installed version's reading_template and Form Designer. Configure the viewer/autoloaders to show T1 by default and registered T2/FLAIR when present. Missing optional sequences must not block reading. Keep the point annotation tool visible, restrict the patient table, and avoid extra questionnaires, processing controls and segmentation tools where supported.
4. Use reading-associated point annotations, not a shared patient-level pointset. Verify independent saving and export. Use the native per-point name as a short free-text note for the pilot; a dedicated marker comment field is not confirmed. Include a completion action even for cases with no lesions.
5. Run acceptance-test.md with two non-admin accounts before inviting clinicians. Share the internal URL and reader-instructions.md only.

[Reading Tool](https://reisertm.github.io/noradoc/chapters/annotation-and-reading-tools/reading-tool.html) · [Marker Tool](https://reisertm.github.io/noradoc/chapters/annotation-and-reading-tools/marker-tool.html) · [Manual import](https://reisertm.github.io/noradoc/chapters/data-import/manual-import.html)

## 4. Export

An authorised reading administrator exports the native reading results and point annotations. Preserve case ID, reader ID, lesion ID, physical coordinates, note and case completion (including zero lesions). Verify coordinate convention against the T1 affine before comparing with hidden model masks. No evaluation code or custom database is needed for the initial pilot.

## Status

NORA installation, real dataset, reader-specific point persistence, optional sequence autoloading, interface configuration and export remain to be tested on the installed instance. No unverified NORA configuration JSON is supplied. The VPN route, HTTPS, access controls, backup and service hosting need local approval. The repository is public: do not commit data, credentials or local server configuration.
