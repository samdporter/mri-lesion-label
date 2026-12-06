# MRI Lesion Label

A browser-based tool for clinicians to mark suspected MRI lesions and add notes, built with [NiiVue](https://github.com/niivue/mono).

## [Try the online demo](https://samdporter.github.io/mri-lesion-label/)

Three real MRI cases from [UPenn-GBM](https://doi.org/10.7937/TCIA.709X-DN49) (CC BY 4.0). No login required. Annotations stay in your browser.

The public demo uses the `Deploy public MRI demo` workflow. In Settings → Pages, select **GitHub Actions**, not branch deployment; publishing the source files directly will break the viewer.

## Run locally

Requires Python 3.10+ and Node.js 20+.

```bash
git clone https://github.com/samdporter/mri-lesion-label.git
cd mri-lesion-label
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
npm install
npm run build
python demo_data.py
python app.py add-reader reader1
python app.py serve
```

Open [localhost:8000](http://localhost:8000) and log in. The demo script creates three synthetic cases for local testing.

## Your own data

```text
data/reader/
  CASE001/baseline/
    T1.nii.gz
    T2.nii.gz       # optional
    FLAIR.nii.gz    # optional
```

All sequences must be registered to the T1 grid. Keep model segmentations in separate, restricted storage, inaccessible to the web service.

## Host within the TRE

Run on an approved server behind an internal HTTPS reverse proxy, accessible over VPN. Use persistent local storage for annotations.

```bash
python app.py --state /path/to/state add-reader clinician1
python app.py --data /path/to/reader --state /path/to/state serve --https
```

Each clinician has their own account and annotations. To export all readings:

```bash
python app.py --state /path/to/state export > results.json
```

[Reader instructions](reader-instructions.md) · [Pre-launch checks](acceptance-test.md)

The TRE deployment and reader isolation must be validated before use with study data.
