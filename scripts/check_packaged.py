"""Run from the project root after building the Windows distribution."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile
import time
import json

from PySide6.QtCore import QCoreApplication
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from instance import Instance

exe = Path("dist/v0.3.0/YiXiaoChuang/YiXiaoChuang.exe").resolve(strict=True)
app = QCoreApplication([])
with tempfile.TemporaryDirectory(dir="build") as tmp:
    root = Path(tmp).resolve()
    env = dict(os.environ, YXC_DATA=str(root/"user"))
    srv = Instance(root/"user")
    assert srv.start()
    signals = []
    srv.requested.connect(lambda: signals.append(True))
    children = [subprocess.Popen([exe], cwd=root, env=env) for _ in range(9)]
    deadline = time.monotonic()+45
    while time.monotonic()<deadline:
        app.processEvents()
        if signals and all(child.poll() is not None for child in children):
            break
        time.sleep(.02)
    assert signals and all(child.poll()==0 for child in children)
    srv.close()
    print("Nine EXE launches returned to the primary instance.")
    subprocess.run([exe,"--smoke"], cwd=root, env=env, check=True, timeout=90)
    report = json.loads((root/"evidence/smoke.json").read_text("utf-8-sig"))
    print(report)
    assert set(report["installed"])=={"zh_en","en_zh"}
    assert "train" in report["zh_en"].lower() and "车" in report["en_zh"]
    assert report["restored"]
