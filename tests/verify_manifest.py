"""Validate tracked file digests; private files may never enter the index."""
from pathlib import Path
import hashlib, json, subprocess
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'versions.json').read_text())
def forbidden(p):
    return any(x in ('.git','.esphome','__pycache__','secrets.yaml','build-only.yaml','candidate-test.yaml','reject-tx.yaml','reject-flow.yaml') for x in Path(p).parts) or p.endswith(('.pcap','.bin','.pyc','.log','.local.json','.local.jsonl')) or ('capture' in Path(p).name and p.endswith('.json'))
files={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and not forbidden(p.relative_to(root).as_posix()) and p.name!='versions.json'}
if (root/'.git').exists():
    tracked=set(subprocess.check_output(['git','ls-files','-z'],cwd=root).decode().strip('\0').split('\0'))
    assert all(not forbidden(p) for p in tracked), 'Private or generated path is tracked'
    assert tracked-{'versions.json'}==files, 'Untracked or missing source'
assert set(manifest['files'])==files, 'Incomplete manifest'
for name,entry in manifest['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==entry['sha256'],name
version=manifest['version']
assert f'version: {version}' in (root/'examples/waveshare-native.yaml').read_text()
assert version in (root/'components/gaszu_rs485_reader/reader.h').read_text()
assert version in (root/'README.md').read_text()
print(f'Verified {len(files)} source files, version {version}')
