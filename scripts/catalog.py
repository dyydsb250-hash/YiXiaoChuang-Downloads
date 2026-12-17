import json, hashlib, zipfile
from pathlib import Path
catalog = {}
for spec in json.loads(Path('index.json').read_text('utf8')):
    pair = spec['from_code'] + '_' + spec['to_code']
    path = Path(pair + '.argosmodel')
    if not zipfile.is_zipfile(path) or spec.get('code') != 'translate-' + pair:
        continue
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if name.endswith('README.md'):
                Path('docs',pair+'.md').write_bytes(z.read(name))
    with path.open('rb') as src:
        catalog[pair] = dict(version=spec['package_version'],url=spec['links'][0],
            bytes=path.stat().st_size,sha256=hashlib.file_digest(src,'sha256').hexdigest())
print(list(catalog))
Path('models.json').write_text(json.dumps(catalog,indent=2),encoding='utf8')
