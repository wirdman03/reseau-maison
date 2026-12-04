#!/usr/bin/env python3
"""Build an ad-hoc signed universal app and a drag-to-Applications DMG."""
from pathlib import Path
import os,subprocess,tempfile,shutil,json
ROOT=Path(__file__).resolve().parents[1]
def main():
 builder=ROOT/'node_modules/.bin/electron-builder'
 subprocess.run([str(builder),'--mac','--universal','--dir','--publish','never'],cwd=ROOT,check=True)
 app=ROOT/'release/mac-universal/Reseau maison Local.app';entitlements=ROOT/'desktop/entitlements.mac.plist'
 subprocess.run(['/usr/bin/codesign','--force','--deep','--sign','-','--entitlements',str(entitlements),str(app)],check=True)
 subprocess.run(['/usr/bin/codesign','--verify','--deep','--strict',str(app)],check=True)
 version=json.loads((ROOT/'package.json').read_text())['version'];target=ROOT/'release'/f'Reseau-maison-Local-{version}-mac-universal.dmg'
 with tempfile.TemporaryDirectory(prefix='reseau-dmg-') as directory:
  stage=Path(directory)/'Reseau maison';stage.mkdir();subprocess.run(['/usr/bin/ditto',str(app),str(stage/app.name)],check=True);(stage/'Applications').symlink_to('/Applications')
  target.unlink(missing_ok=True);subprocess.run(['/usr/bin/hdiutil','create','-volname','Reseau maison Local','-srcfolder',str(stage),'-format','UDZO',str(target)],check=True)
 subprocess.run(['/usr/bin/hdiutil','verify',str(target)],check=True)
 print(target)
if __name__=='__main__':main()
