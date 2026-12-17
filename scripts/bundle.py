"""Prepare the verified English/Chinese CPU models in a clean build directory."""
from pathlib import Path
import sys
import shutil
import tempfile
import os

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
dest = root/'build'/'bundled'
dest.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
    os.environ['YXC_DATA']=tmp
    import models
    for key in ('en_zh','zh_en'):
        models.install(key, root/(key+'.argosmodel'))
        folder=models.PACKS/key
        if not models.valid_package(folder,key) or 'CC-BY 4.0' not in (folder/'README.md').read_text('utf8'):
            raise ValueError('Missing package or attribution: '+key)
        (folder/'ATTRIBUTION.txt').write_text(
            'OPUS-MT (Jörg Tiedemann and Santhosh Thottingal, 2020) via Argos Translate.\n'
            +models.CATALOG[key]['url']+'\nhttps://creativecommons.org/licenses/by/4.0/\n'
            'Packaged for CPU inference without the Stanza files. Model weights unchanged.\n',encoding='utf8')
        shutil.copytree(folder,dest/key,dirs_exist_ok=True)
        print('Verified',key)
