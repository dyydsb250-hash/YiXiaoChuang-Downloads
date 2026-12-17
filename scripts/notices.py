from pathlib import Path
import importlib.metadata as md
import shutil,sys
target=Path('licenses')
for dist in md.distributions():
    name=dist.name
    for entry in dist.files or []:
        if any(s in str(entry).lower() for s in ('license','copying','notice')) and '.dist-info' in str(entry):
            path=Path(dist.locate_file(entry))
            if path.is_file():
                out=target/name/Path(*entry.parts[1:])
                out.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,out)
if (Path(sys.base_prefix)/'LICENSE.txt').exists(): shutil.copyfile(Path(sys.base_prefix)/'LICENSE.txt',target/'Python.txt')

