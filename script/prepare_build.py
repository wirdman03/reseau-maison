#!/usr/bin/env python3
from pathlib import Path
import os,shutil,subprocess,sys,json
SOURCE=Path(__file__).resolve().parents[1];BUILD=Path(os.environ.get('RESEAU_BUILD_ROOT',str(Path.home()/'Library/Caches/ReseauMaisonApp/desktop-build') if sys.platform=='darwin' else str(Path.home()/'.cache/ReseauMaisonApp/desktop-build')))
BUILD.mkdir(parents=True,exist_ok=True)
ignore=shutil.ignore_patterns('._*','__pycache__','.DS_Store','node_modules')
for name in ['desktop','server','dist','licenses','tests','script','frontend']:
 target=BUILD/name
 if target.exists():shutil.rmtree(target)
 shutil.copytree(SOURCE/name,target,ignore=ignore)
for name in ['package.json','kit.py']:
 shutil.copy2(SOURCE/name,BUILD/name)
engine=BUILD/'engine'
if engine.exists():shutil.rmtree(engine)
engine.mkdir();shutil.copy2(SOURCE/'kit.py',engine/'kit.py')
for name in ['server','dist']:shutil.copytree(SOURCE/name,engine/name,ignore=ignore)
if not (BUILD/'node_modules/electron').exists() or json.loads((BUILD/'node_modules/electron/package.json').read_text())['version']!='45.6.1':
 if (SOURCE/'package-lock.json').exists():shutil.copy2(SOURCE/'package-lock.json',BUILD/'package-lock.json')
 subprocess.run([shutil.which('npm') or 'npm','ci' if (BUILD/'package-lock.json').exists() else 'install','--no-audit','--no-fund'],cwd=BUILD,check=True)
shutil.copy2(BUILD/'package-lock.json',SOURCE/'package-lock.json')
if (BUILD/'runtime-manifest.json').exists():shutil.copy2(BUILD/'runtime-manifest.json',SOURCE/'runtime-manifest.json')
for directory in [engine,BUILD/'server',BUILD/'dist',BUILD/'licenses',BUILD/'desktop',BUILD/'runtime']:
 if not directory.exists():continue
 for p in [directory,*directory.rglob('*')]:
  if p.is_symlink():continue
  if p.is_dir():p.chmod(0o755)
  elif p.is_file():
   with p.open('rb') as f:magic=f.read(4)
   p.chmod(0o755 if magic in [b'\xca\xfe\xba\xbe',b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xbe\xba\xfe\xca'] or p.suffix.lower()=='.exe' else 0o644)
print(str(BUILD))
