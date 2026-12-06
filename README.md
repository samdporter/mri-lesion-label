# MRI lesion labelling

A small, self-hosted NiiVue viewer. Clinicians inspect MRI, mark lesions and add notes. Annotations are saved independently for each reader.

## Online demo

[Open the GitHub Pages demo](https://samdporter.github.io/nora-mri-test/). Three public UPenn-GBM MRI cases ([data source and terms](https://samdporter.github.io/nora-mri-test/data-source.html), CC BY 4.0). Annotations stay in your browser; no login or TRE connection.

## Try it on a Mac or Linux

Requires Python 3.10+ and Node.js 20+.

```bash
git clone https://github.com/samdporter/nora-mri-test.git
cd nora-mri-test
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
npm run build
python demo_data.py
python app.py add-reader reader1
python app.py serve
```

Open http://localhost:8000 and log in with the password you entered. Add a second reader with `python app.py add-reader reader2`.

## Your MRI data

```text
data/reader/
  CASE001/baseline/
    T1.nii.gz
    T2.nii.gz       # optional
    FLAIR.nii.gz    # optional
```

Use registered images on the T1 voxel grid. Keep model masks in a separate restricted directory; never give the web service access to them. The local demo script generates synthetic images and separate reference masks.

For real example MRI, [download the MS dataset](https://data.mendeley.com/datasets/8bctsm8jz7/1). Run `python prepare_data.py archive.zip --output ms-data --t1-only` then `python app.py --data ms-data/reader serve`. The masks are expert labels, not model outputs. Dataset: [Ali M Muslim (2022), CC BY 4.0](https://doi.org/10.17632/8bctsm8jz7.1).

## On SGE

Run on an approved persistent server, with the SQLite state on local persistent storage, behind an internal HTTPS reverse proxy accessible over VPN.

```bash
python app.py --data /path/to/reader --state /path/to/state serve --https
```

Use the same state directory when adding readers or exporting. Export results with `python app.py --state /path/to/state export > results.json`.

[Reader instructions](reader-instructions.md) · [Pre-launch checks](acceptance-test.md) · [NiiVue source](https://github.com/niivue/mono)

Development pilot; not yet validated in the browser or on SGE.
