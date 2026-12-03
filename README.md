# NORA MRI lesion labelling pilot

Native NORA, not a replacement viewer. Three real MS MRI cases by default, with T1, T2, FLAIR and separate consensus lesion masks. Two independent test readers. For research evaluation only.

## 1. Install NORA on a Linux server

Prerequisites: Git, Docker, jq, access to the NORA source repository and any required NORA licence. The upstream installer is interactive. Run on an internal Linux host, not GitHub Pages. On Debian/Ubuntu, the upstream guide uses `sudo apt-get install docker.io git jq`.

```bash
bash install-nora.sh
```

This clones the actual NORA source from https://bitbucket.org/reisert/dpx.git and invokes `./install`. Use `NORA_REPO` to set your authorised clone URL if needed. Review `nora/conf/main.conf`, particularly DPXUSER and DPXGROUP; then:

```bash
cd nora
./dpxcontrol docker build
./dpxcontrol start
./dpxcontrol status
```

Upstream documents `http://localhost:81` and initial login `root` / `dpxuser`. Change the initial password before allowing other users to access it. On a trusted internal network use `http://<server-hostname>:81` if the service is listening on that interface and the firewall allows it. Configure HTTPS and institutional access controls before using sensitive data. Do not publish the default installation to the internet. For startup errors see `nora/var/syslogs/` and the upstream install guide.

Official instructions: https://reisertm.github.io/noradoc/chapters/installation-and-administration/nora-inside-a-docker.html

## 2. Prepare real labelled MRI data

Download the original ZIP (711 MB) from https://data.mendeley.com/datasets/8bctsm8jz7/1 and run from this repository:

```bash
python3 prepare_data.py /path/to/downloaded.zip
```

Select other patients with `--patients 4 5 6`. Python standard library only. The script extracts six volumes per patient, compresses them without altering image geometry, and does not extract clinical metadata.

```
data/
  reader/MS001/baseline/{T1,T2,FLAIR}.nii.gz
  reference/MS001/baseline/{T1,T2,FLAIR}_lesion_mask.nii.gz
  ...
```

MRI sequences may have different acquisition grids; do not assume co-registration. Use FLAIR as the primary reading image and its corresponding mask as the reference. No patient data are bundled in this repository. The original archive is larger than the selected subset.

Data attribution: Ali M Muslim (2022), Brain MRI Dataset of Multiple Sclerosis with Consensus Manual Lesion Segmentation and Patient Meta Information, Mendeley Data V1, https://doi.org/10.17632/8bctsm8jz7.1 (CC BY 4.0). Dataset paper: https://pmc.ncbi.nlm.nih.gov/articles/PMC9043670/. Changes: selected cases, renamed and losslessly gzip-compressed NIfTI files; no voxel modifications.

## 3. Import into native NORA

Create a test project `MRI_LESION_PILOT` and three subjects MS001–MS003, each with a baseline study. In the web UI select each subject/study, drag the three files from its `data/reader` folder into NORA and upload. Do not upload `data/reference` to the reader project. An administrator can inspect the reference masks separately after readers finish.

For a backend import, the documented default storage structure is `<pid>/<sid>`. Check the project settings and actual data root first, copy the contents of `data/reader/` into the project directory and register them with `nora -p MRI_LESION_PILOT /actual/data/root/MRI_LESION_PILOT`. Run this on the backend where the `nora` CLI is available.

Docs: https://reisertm.github.io/noradoc/chapters/data-import/manual-import.html and https://reisertm.github.io/noradoc/chapters/data-import/create-project-from-existing-data.html

## 4. Configure the native reading workflow

Create two separate non-admin users, e.g. reader_a and reader_b, grant access to the test project, and create a reading via the R toolbar. Select independent/individual mode and blind readers to previous results; use the installation's own reading template and form designer rather than assuming an undocumented JSON schema. Configure a FLAIR autoloader, point annotation, a case-level notes text field and a completion workflow. Use the instructions in `reader-instructions.md`.

Open the Marker Tool (wrench menu), select New+ > pointset, activate the pen and click suspected lesions. Rename each point in the list (use a short lesion ID and note as the point name for this initial pilot). Save the pointset. Verify that the reading captures the annotations independently for each reader, rather than writing to a shared patient annotation file; if not, stop and adjust the native reading configuration before proceeding. Dedicated free-text per marker beyond its name is not confirmed.

Docs: https://reisertm.github.io/noradoc/chapters/annotation-and-reading-tools/marker-tool.html and https://reisertm.github.io/noradoc/chapters/annotation-and-reading-tools/reading-tool.html

## 5. Acceptance test

Use `acceptance-test.md`. Do not treat a successful installation alone as validation of independent annotation and export.

## Verification status

The data extraction script has a local synthetic ZIP unit test. No NORA server or actual dataset download was possible in the authoring environment. Source access, NORA licensing, exact reading form configuration, marker-specific notes and coordinate export remain to be tested on the real NORA instance.
