# MRI lesion labelling

A shared NORA viewer for clinicians to mark suspected MRI lesions and add notes.

## Getting started

On the server, with Docker, Git and jq installed:

```bash
git clone https://github.com/samdporter/nora-mri-test.git
cd nora-mri-test
bash install-nora.sh
cd nora
./dpxcontrol docker build
./dpxcontrol start
```

Review the generated configuration before building. Open the server on port 81 for initial testing.

[Official NORA installation guide](https://reisertm.github.io/noradoc/chapters/installation-and-administration/nora-inside-a-docker.html)

## MRI data

```text
reader/
  CASE001/baseline/
    T1.nii.gz
    T2.nii.gz       # optional
    FLAIR.nii.gz    # optional
model/
  CASE001/baseline/
    model_seg.nii.gz
```

All images and masks should be on the T1 grid. Keep model masks in separate restricted storage, inaccessible to clinicians and the reader service.

For a quick test, [download example MRI data](https://data.mendeley.com/datasets/8bctsm8jz7/1) and run `python3 prepare_data.py archive.zip`. Import T1 only until the optional sequences have been registered. The supplied masks are expert annotations, not model predictions.

## Set up a reading

1. Import the reader images into NORA.
2. Create individual clinician accounts and an independent, blinded reading.
3. Enable point annotations, notes and case completion.
4. Share the internal HTTPS URL over VPN.

[Reading Tool guide](https://reisertm.github.io/noradoc/chapters/annotation-and-reading-tools/reading-tool.html)

## For clinicians

Log in, review the MRI, click each suspected lesion, add a note and move to the next case.

[Reader instructions](reader-instructions.md) · [Pre-launch checks](acceptance-test.md)

**Before clinical use:** agree persistent hosting with the SGE administrators, change default credentials and verify reader isolation, notes and exports. The live NORA workflow is not yet tested.

Example data: Ali M Muslim (2022), [Mendeley Data](https://doi.org/10.17632/8bctsm8jz7.1), CC BY 4.0.
