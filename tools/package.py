#!/usr/bin/env python3
"""Package the built component; do not install or publish it."""
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile
ROOT=Path(__file__).resolve().parents[1]
package=ROOT/'sketched-gears-sc'
manifest=json.loads((package/'plugin.json').read_text())
archive=ROOT/'dist'/f'sketched-gears-sc-{manifest["version"]}.zip'
archive.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for name in ['plugin.json','sketched-gears-sc.wasm']:
        z.write(package/name,name)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
subprocess.run(['solidcraft-cli','plugin','check',str(archive)],check=True,stdout=subprocess.DEVNULL)
sha=hashlib.sha256(archive.read_bytes()).hexdigest()
archive.with_suffix('.zip.sha256').write_text(f'{sha}  {archive.name}\n')
print(archive)
print(sha)
