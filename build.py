#!/usr/bin/env python3
"""Rebuild in an isolated temporary directory; no symlink requirement on the source disk."""
from pathlib import Path
import tempfile,shutil,subprocess,os
ROOT=Path(__file__).resolve().parent
npm=shutil.which('npm')
if not npm:raise SystemExit('Node.js et npm sont nécessaires uniquement pour modifier/recompiler ; le build livré fonctionne avec Python seul.')
with tempfile.TemporaryDirectory(prefix='reseau-kit-build-') as directory:
 build=Path(directory)
 for name in ['package.json','package-lock.json','index.html']:shutil.copy2(ROOT/'frontend'/name,build/name)
 for name in ['src','public']:shutil.copytree(ROOT/'frontend'/name,build/name,ignore=shutil.ignore_patterns('._*','.DS_Store'))
 subprocess.run([npm,'ci','--ignore-scripts','--no-audit','--no-fund'],cwd=build,check=True)
 subprocess.run([npm,'run','build'],cwd=build,check=True)
 target=ROOT/'dist';next_build=ROOT/'dist-next'
 if next_build.exists():shutil.rmtree(next_build)
 shutil.copytree(build/'dist',next_build)
 if target.exists():shutil.rmtree(target)
 next_build.rename(target)
print('Build terminé. Aucun service installé ou relancé.')
