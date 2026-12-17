"""Pinned Argos model installer. No index refresh, telemetry or online detection."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get('YXC_DATA', Path(os.environ['LOCALAPPDATA']) / 'YiXiaoChuang'
                           if getattr(sys, 'frozen', False) else ROOT / '.data'))
PACKS = DATA / 'models'
CATALOG = json.loads((ROOT / 'models.json').read_text('utf-8-sig'))


BUILTIN = ROOT / 'bundled'


def model_path(pair):
    return (BUILTIN if bundled(pair) else PACKS) / pair


def bundled(pair):
    return pair in ('en_zh','zh_en') and valid_builtin(pair)


def valid_builtin(pair):
    try:
        return valid_package(BUILTIN / pair,pair)
    except (OSError,UnicodeError,ValueError):
        return False


def installed(pair):
    folder = model_path(pair)
    try:
        return valid_package(folder, pair)
    except (OSError, UnicodeError, ValueError):
        return False


def valid_package(folder, pair):
    if not (folder / '.ready').is_file():
        return False
    if (folder / 'sizes.json').is_file():
        sizes=json.loads((folder / 'sizes.json').read_text('utf8'))
        if not isinstance(sizes,dict) or any((folder / k).stat().st_size != v for k,v in sizes.items()):
            return False
    return all((folder / name).is_file() and (folder / name).stat().st_size > 0 for name in
               ('metadata.json', 'model/model.bin', 'sentencepiece.model', '.ready')) and (
        folder / '.ready').read_text('ascii') == CATALOG[pair]['sha256']


def install(pair, archive):
    spec = CATALOG[pair]
    with open(archive, 'rb') as src:
        if hashlib.file_digest(src, 'sha256').hexdigest() != spec['sha256']:
            raise ValueError('文件校验失败，请重新下载')
    PACKS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=PACKS) as tmp, zipfile.ZipFile(archive) as z:
        folder = Path(tmp) / 'pack'
        for item in z.infolist():
            rel = item.filename.partition('/')[2]
            if item.is_dir() or not (rel.startswith('model/') or rel in
                    ('metadata.json','sentencepiece.model','README.md','LICENSE')):
                continue
            dest = (folder / rel).resolve()
            if not dest.is_relative_to(folder):
                raise ValueError('语言包路径无效')
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(item) as source, dest.open('wb') as out:
                shutil.copyfileobj(source, out)
        meta = json.loads((folder / 'metadata.json').read_text('utf8'))
        if pair != meta['from_code'] + '_' + meta['to_code'] or meta['package_version'] != spec['version']:
            raise ValueError('语言包版本或方向错误')
        sizes = {f.relative_to(folder).as_posix(): f.stat().st_size for f in folder.rglob('*') if f.is_file()}
        (folder / 'sizes.json').write_text(json.dumps(sizes),encoding='utf8')
        (folder / '.ready').write_text(spec['sha256'], 'ascii')
        if installed(pair):
            return
        target = PACKS / pair
        if target.is_symlink() or target.is_junction():
            raise ValueError('语言包目录不能是链接')
        backup = None
        if target.exists():
            from uuid import uuid4
            backup = PACKS / (pair + '.incomplete-' + uuid4().hex)
            target.rename(backup)
        try:
            folder.rename(target)
        except OSError:
            if backup and not target.exists():
                backup.rename(target)
            raise


def download(pair, progress, cancel):
    import httpx
    spec = CATALOG[pair]
    DATA.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DATA) as tmp:
        path = Path(tmp) / 'download.zip'
        with httpx.stream('GET', spec['url'], timeout=25, follow_redirects=False) as response:
            response.raise_for_status()
            with path.open('wb') as output:
                for chunk in response.iter_bytes(131072):
                    if cancel.is_set():
                        return
                    output.write(chunk)
                    if output.tell() > spec['bytes']:
                        raise ValueError('语言包大小异常')
                    progress(output.tell(), spec['bytes'])
        if not cancel.is_set():
            install(pair, path)


if __name__ == '__main__':
    for key in sys.argv[1:] or CATALOG:
        install(key, ROOT / (key + '.argosmodel'))
        print(key, installed(key))
