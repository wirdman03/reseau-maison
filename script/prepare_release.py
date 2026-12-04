#!/usr/bin/env python3
"""Release-only assets: tracked source plus successful platform downloads."""
from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
def main():
 version=json.loads((ROOT/'package.json').read_text())['version'];assets=ROOT/'release-assets';assets.mkdir(exist_ok=True)
 for platform in ['macos','windows']:
  report=json.loads((assets/f'verification-{platform}.json').read_text())
  if not all(report.get(k) is True for k in ['nativeLaunch','freshState','encryptedVault','persistentAccessAfterRestart','genericApiAfterRestart','manualTopologyPreserved','onboardingNotRepeated']):raise ValueError('Native checks must pass before publishing')
 archive=assets/f'Reseau-maison-Local-{version}-sources.zip'
 subprocess.run(['git','archive','--format=zip','--prefix=reseau-maison-local/','-o',str(archive),'HEAD'],cwd=ROOT,check=True)
 records=[]
 for file in sorted(assets.iterdir()):
  if file.is_file() and file.name!='SHA256SUMS.txt':records.append(hashlib.sha256(file.read_bytes()).hexdigest()+'  '+file.name)
 (assets/'SHA256SUMS.txt').write_text('\n'.join(records)+'\n')
 print('Verified native checks, source archive and release checksums prepared')
if __name__=='__main__':main()
