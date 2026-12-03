#!/usr/bin/env python3
"""Build the retained KDC site with local advocate data and the embedded बहस form."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

SOURCE = Path(__file__).resolve().parents[1]
OUTPUT = SOURCE / "dist"


def build():
    subprocess.run(["node", "--check", "preview-editor.js"], cwd=SOURCE, check=True)
    subprocess.run(["node", "preview-editor.test.cjs"], cwd=SOURCE, check=True)
    records = json.loads((SOURCE / "advocatedata.json").read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError("advocatedata.json must contain a nonempty record array")
    for number, record in enumerate(records, 1):
        if not isinstance(record, dict) or not record.get("name") or not record.get("licenceNo"):
            raise ValueError(f"Advocate record {number} needs name and licenceNo")
    script = ("/* Generated from advocatedata.json. */\nwindow.ADVOCATE_DATA = "
              + json.dumps(records, ensure_ascii=False, separators=(",", ":")) + ";\n").encode()
    data_name = "advocatedata." + hashlib.sha256(script).hexdigest()[:16] + ".js"
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    OUTPUT.mkdir()
    for path in SOURCE.iterdir():
        if path.is_file() and path.suffix in {".html", ".js", ".css", ".txt", ".json"}:
            shutil.copyfile(path, OUTPUT / path.name)
    jurisdiction_texts = {
        path.stem[2:]: path.read_text(encoding="utf-8-sig").strip()
        for path in sorted(SOURCE.glob("J_*.txt")) if path.stem[2:]
    }
    runtime = OUTPUT / "cause-list-runtime.js"
    start = "/* J_FILES_BEGIN */"
    end = "/* J_FILES_END */"
    before, catalog = runtime.read_text(encoding="utf-8").split(start)
    _, after = catalog.split(end)
    runtime.write_text(before + start + " " + json.dumps(jurisdiction_texts, ensure_ascii=False)
                       + " " + end + after, encoding="utf-8")
    for name in ("order", "inputs", "assets"):
        if (SOURCE / name).is_dir():
            shutil.copytree(SOURCE / name, OUTPUT / name)
    dates = sorted(p.name for p in OUTPUT.glob("index*.html") if re.fullmatch(r"index[0-9]{8}\.html", p.name))
    (OUTPUT / "cause-list-files.js").write_text(json.dumps(dates))
    form = (SOURCE / "bahas.html").read_text(encoding="utf-8")
    tag = '<script src="advocatedata.js"></script>'
    if form.count(tag) != 1:
        raise ValueError("bahas.html must load advocatedata.js exactly once")
    (OUTPUT / "bahas.html").write_text(form.replace(tag, f'<script src="{data_name}"></script>'), encoding="utf-8")
    (OUTPUT / data_name).write_bytes(script)
    (OUTPUT / "advocatedata.js").write_bytes(script)
    (OUTPUT / ".nojekyll").touch()
    print(f"Built readymadeorders2 with {len(records):,} advocate records")


if __name__ == "__main__":
    build()

