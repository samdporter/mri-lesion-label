"""Small multi-reader MRI lesion study server. No model data is served."""
import argparse
import csv
import getpass
import hmac
import io
import json
import math
import os
import re
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import nibabel as nib
import numpy as np
from flask import Flask, abort, jsonify, redirect, render_template_string, request, send_file, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent
SEQUENCES = ("T1", "T2", "FLAIR")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}")
SCHEMA = """
CREATE TABLE IF NOT EXISTS readers (name TEXT PRIMARY KEY, password TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS readings (
 reader TEXT NOT NULL REFERENCES readers(name), case_id TEXT NOT NULL,
 revision INTEGER NOT NULL, completed INTEGER NOT NULL,
 points TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(reader, case_id));
"""
LOGIN = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>MRI lesion labelling</title>
<style>body{font:16px system-ui,sans-serif;background:#f4f6f8;display:grid;place-items:center;min-height:95vh}
main{width:min(340px,85vw);background:white;padding:32px;border:1px solid #d6dde4;border-radius:8px}
h1{font-size:22px}label{display:block;margin-top:16px}input{width:100%;box-sizing:border-box;padding:10px;margin-top:5px;border:1px solid #b9c4ce;border-radius:5px;font:inherit}
button{margin-top:20px;width:100%;padding:10px;border:0;background:#244c6c;color:white;border-radius:5px;font:inherit}.error{color:#a32626}</style></head>
<body><main><h1>MRI lesion labelling</h1>{% if error %}<p class="error">{{error}}</p>{% endif %}
<form method="post"><input type="hidden" name="csrf" value="{{csrf}}">
<label>Username<input name="reader" autocomplete="username" required></label>
<label>Password<input name="password" type="password" autocomplete="current-password" required></label>
<button>Log in</button></form></main></body></html>"""


def db(path):
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_state(directory):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    secret_path = directory / "secret"
    try:
        fd = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        pass
    else:
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    path = directory / "readings.sqlite"
    with closing(db(path)) as conn:
        conn.executescript(SCHEMA)
        conn.commit()
    os.chmod(path, 0o600)
    return path, secret_path.read_text().strip()


def scan_cases(root):
    root = Path(root).resolve(strict=True)
    cases = {}
    for case in sorted(root.iterdir()):
        if not IDENTIFIER.fullmatch(case.name) or case.is_symlink() or not case.is_dir():
            raise ValueError(f"Unexpected case entry: {case}")
        study = case / "baseline"
        if not study.is_dir() or study.is_symlink() or set(case.iterdir()) != {study}:
            raise ValueError(f"Expected one baseline directory: {case}")
        names = {p.name for p in study.iterdir()}
        allowed = {f"{seq}.nii.gz" for seq in SEQUENCES}
        if "T1.nii.gz" not in names or not names <= allowed:
            raise ValueError(f"Missing T1 or unexpected files: {study}")
        ref = None
        images = {}
        for seq in SEQUENCES:
            path = study / f"{seq}.nii.gz"
            if path.name not in names:
                continue
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Not a regular MRI file: {path}")
            img = nib.load(str(path))
            if len(img.shape) != 3 or not np.isfinite(img.affine).all() or np.linalg.matrix_rank(img.affine[:3,:3]) != 3:
                raise ValueError(f"Invalid 3D image: {path}")
            if img.header.get_xyzt_units()[0] not in ("mm", "unknown"):
                raise ValueError(f"Expected millimetre geometry: {path}")
            if ref is None:
                ref = img
            elif img.shape != ref.shape or not np.allclose(img.affine, ref.affine, atol=1e-3, rtol=0):
                raise ValueError(f"{path} is not on the T1 grid")
            images[seq] = path
        cases[case.name] = {"images": images, "shape": ref.shape, "affine": ref.affine}
    if not cases:
        raise ValueError("No cases found")
    return cases


def read_state(conn, reader, case_id):
    row = conn.execute("SELECT * FROM readings WHERE reader=? AND case_id=?", (reader, case_id)).fetchone()
    if row is None:
        return {"revision":0, "completed":False, "points":[]}
    return {"revision":row["revision"], "completed":bool(row["completed"]), "points":json.loads(row["points"])}


def validate_points(points, case):
    if not isinstance(points, list) or len(points) > 1000:
        raise ValueError("Invalid lesion list")
    inverse = np.linalg.inv(case["affine"])
    seen, result = set(), []
    for point in points:
        if not isinstance(point, dict):
            raise ValueError("Invalid lesion")
        ident, mm, note = point.get("id"), point.get("mm"), point.get("note")
        if not isinstance(ident, str) or not IDENTIFIER.fullmatch(ident) or ident in seen:
            raise ValueError("Invalid or duplicate lesion ID")
        if not isinstance(mm, list) or len(mm) != 3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in mm):
            raise ValueError("Invalid lesion coordinates")
        if not isinstance(note, str) or len(note) > 2000:
            raise ValueError("Invalid lesion note")
        vox = nib.affines.apply_affine(inverse, mm)
        if np.any(vox < -0.5001) or np.any(vox > np.array(case["shape"])-0.4999):
            raise ValueError("Lesion is outside the T1 volume")
        seen.add(ident)
        result.append({"id":ident,"mm":[float(x) for x in mm],"note":note})
    return result


def marker_image(case, points):
    """Display-only 2 mm-radius dots; stored coordinates are not quantised."""
    affine, shape = case["affine"], case["shape"]
    inv = np.linalg.inv(affine)
    mask = np.zeros(shape, dtype=np.uint8)
    reach = np.ceil(2 * np.linalg.norm(inv[:3,:3], axis=1)).astype(int) + 1
    for point in points:
        mm = np.asarray(point["mm"])
        vox = nib.affines.apply_affine(inv, mm)
        centre = np.clip(np.rint(vox).astype(int), 0, np.array(shape)-1)
        lo, hi = np.maximum(centre-reach,0), np.minimum(centre+reach+1,shape)
        grid = np.stack(np.meshgrid(*(np.arange(a,b) for a,b in zip(lo,hi)),indexing="ij"),axis=-1)
        inside = np.linalg.norm(nib.affines.apply_affine(affine,grid)-mm,axis=-1) <= 2
        block = tuple(slice(a,b) for a,b in zip(lo,hi))
        mask[block] |= inside.astype(np.uint8)
        mask[tuple(centre)] = 1
    img = nib.Nifti1Image(mask, affine)
    img.header.set_xyzt_units("mm")
    import gzip
    return io.BytesIO(gzip.compress(img.to_bytes()))


def create_app(data_root, state_dir, https=False):
    data_root, state_dir = Path(data_root).resolve(), Path(state_dir).resolve()
    if state_dir == data_root or data_root in state_dir.parents or state_dir in data_root.parents:
        raise ValueError("Reader images and state must be in separate directories")
    cases = scan_cases(data_root)
    database, secret = init_state(state_dir)
    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=secret, SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
                      SESSION_COOKIE_SECURE=https, MAX_CONTENT_LENGTH=4*1024*1024)

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    def error(exc):
        return jsonify(error=exc.description), exc.code

    def token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    def require_reader():
        reader = session.get("reader")
        if not reader:
            abort(401, "Please log in")
        return reader

    def check_csrf(value):
        if not hmac.compare_digest(str(value or ""), token()):
            abort(403, "Invalid request token")

    def get_case(case_id):
        if case_id not in cases:
            abort(404, "Unknown case")
        return cases[case_id]

    @app.route("/login", methods=["GET","POST"])
    def login():
        if request.method == "POST":
            check_csrf(request.form.get("csrf"))
            name = request.form.get("reader","")
            password = request.form.get("password","")
            with closing(db(database)) as conn:
                row = conn.execute("SELECT password FROM readers WHERE name=?", (name,)).fetchone()
            if row and check_password_hash(row["password"], password):
                session.clear()
                session["reader"] = name
                token()
                return redirect("/")
            return render_template_string(LOGIN, csrf=token(), error="Incorrect username or password"), 401
        return render_template_string(LOGIN, csrf=token(), error=None)

    @app.get("/")
    def index():
        if not session.get("reader"):
            return redirect("/login")
        if not (ROOT/"dist/index.html").is_file():
            return "Build the viewer first: npm install && npm run build", 503
        return send_from_directory(ROOT/"dist","index.html")

    @app.get("/assets/<path:name>")
    def assets(name):
        return send_from_directory(ROOT/"dist/assets",name)

    @app.get("/api/session")
    def info():
        return jsonify(reader=require_reader(),csrf=token())

    @app.post("/api/logout")
    def logout():
        require_reader()
        check_csrf(request.headers.get("X-CSRF-Token"))
        session.clear()
        return jsonify(ok=True)

    @app.get("/api/cases")
    def case_list():
        reader = require_reader()
        with closing(db(database)) as conn:
            return jsonify([{"id":ident,"sequences":list(case["images"]),
                             "completed":read_state(conn,reader,ident)["completed"]}
                            for ident,case in cases.items()])

    @app.get("/api/cases/<case_id>/images/<seq>.nii.gz")
    def image(case_id,seq):
        require_reader()
        path = get_case(case_id)["images"].get(seq)
        if path is None or path.is_symlink() or not path.is_file():
            abort(404)
        # Only prevalidated MRI paths are ever served, never arbitrary disk paths.
        return send_file(path,mimetype="application/octet-stream",conditional=False)

    @app.get("/api/cases/<case_id>/markers.nii.gz")
    def markers(case_id):
        reader = require_reader()
        case = get_case(case_id)
        with closing(db(database)) as conn:
            points = read_state(conn,reader,case_id)["points"]
        return send_file(marker_image(case,points),mimetype="application/octet-stream",download_name="markers.nii.gz")

    @app.route("/api/cases/<case_id>",methods=["GET","PUT"])
    def reading(case_id):
        reader = require_reader()
        case = get_case(case_id)
        with closing(db(database)) as conn:
            if request.method == "GET":
                return jsonify(read_state(conn,reader,case_id))
            check_csrf(request.headers.get("X-CSRF-Token"))
            payload = request.get_json(silent=True)
            if not isinstance(payload,dict) or type(payload.get("revision")) is not int or type(payload.get("completed")) is not bool:
                abort(400,"Invalid reading")
            try:
                points = validate_points(payload.get("points"),case)
            except (ValueError,OverflowError) as exc:
                abort(400,str(exc))
            conn.execute("BEGIN IMMEDIATE")
            old = read_state(conn,reader,case_id)
            if payload["revision"] != old["revision"]:
                abort(409,"This case changed in another tab. Reload before editing.")
            revision = old["revision"] + 1
            completed = payload["completed"]
            conn.execute("""INSERT INTO readings(reader,case_id,revision,completed,points,updated)
                VALUES(?,?,?,?,?,?) ON CONFLICT(reader,case_id) DO UPDATE SET revision=excluded.revision,
                completed=excluded.completed,points=excluded.points,updated=excluded.updated""",
                (reader,case_id,revision,int(completed),json.dumps(points,allow_nan=False),datetime.now(timezone.utc).isoformat()))
            conn.commit()
            return jsonify(revision=revision,completed=completed,points=points)
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data",type=Path,default=ROOT/"data/reader")
    parser.add_argument("--state",type=Path,default=ROOT/"state")
    commands = parser.add_subparsers(dest="command",required=True)
    add = commands.add_parser("add-reader")
    add.add_argument("name")
    serve = commands.add_parser("serve")
    serve.add_argument("--host",default="127.0.0.1")
    serve.add_argument("--port",type=int,default=8000)
    serve.add_argument("--https",action="store_true",help="Secure cookies behind an HTTPS reverse proxy")
    commands.add_parser("export")
    args = parser.parse_args()
    os.umask(0o077)
    if args.command == "serve":
        from waitress import serve as run
        app = create_app(args.data,args.state,args.https)
        run(app,host=args.host,port=args.port)
    elif args.command == "add-reader":
        if not IDENTIFIER.fullmatch(args.name):
            parser.error("Invalid reader name")
        password = getpass.getpass("Password (at least 12 characters): ")
        if len(password)<12 or password!=getpass.getpass("Repeat password: "):
            parser.error("Passwords do not match or are too short")
        database,_ = init_state(args.state)
        with closing(db(database)) as conn:
            try:
                conn.execute("INSERT INTO readers VALUES(?,?)",(args.name,generate_password_hash(password)))
                conn.commit()
            except sqlite3.IntegrityError:
                parser.error("Reader already exists")
        print("Reader created")
    else:
        database,_ = init_state(args.state)
        with closing(db(database)) as conn:
            rows = conn.execute("SELECT * FROM readings ORDER BY reader,case_id").fetchall()
            print(json.dumps([{"reader":r["reader"],"case_id":r["case_id"],"completed":bool(r["completed"]),
              "updated":r["updated"],"coordinate_system":"NIfTI world mm (RAS+ convention)",
              "points":json.loads(r["points"])} for r in rows],indent=2))


if __name__ == "__main__":
    main()
