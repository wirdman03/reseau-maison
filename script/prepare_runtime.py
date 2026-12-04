#!/usr/bin/env python3
"""Fetch official, checksum-pinned runtimes into this build, never install them."""
from pathlib import Path
import argparse,hashlib,json,os,platform,shutil,subprocess,urllib.request,ssl,zipfile
ROOT=Path(os.environ.get('RESEAU_BUILD_ROOT',str(Path(__file__).resolve().parents[1])))
MAC=('python-3.15.2-macos11.pkg','2c6104475535b720b45774c68b0dfc9fcca2235353cf9ff81e05488f89845396')
WIN=('python-3.15.2-embed-amd64.zip','d012f3aa29cf07436dae8aea1fec0fd195c2612a0b059b1f915ae0afb9ad1f62')
def download(cache,record):
 name,digest=record;p=cache/name;url='https://www.python.org/ftp/python/3.15.2/'+name
 if not p.exists():
  tmp=p.with_suffix('.download')
  if platform.system()=='Darwin':subprocess.run(['/usr/bin/curl','--fail','--silent','--show-error','--location','--max-time','180',url,'-o',str(tmp)],check=True)
  else:
   with urllib.request.urlopen(url,timeout=60,context=ssl.create_default_context()) as r,open(tmp,'wb') as f:shutil.copyfileobj(r,f)
  if hashlib.sha256(tmp.read_bytes()).hexdigest()!=digest:tmp.unlink();raise ValueError('Runtime checksum mismatch')
  tmp.replace(p)
 if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Runtime checksum mismatch')
 return p
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--platform',choices=['mac','win','all'],default='mac' if platform.system()=='Darwin' else 'win');args=parser.parse_args()
 cache=Path(os.environ.get('RESEAU_RUNTIME_CACHE',str(Path.home()/'Library/Caches/ReseauMaisonApp') if platform.system()=='Darwin' else str(Path.home()/'.cache/ReseauMaisonApp')));cache.mkdir(parents=True,exist_ok=True)
 if args.platform in ['mac','all']:
  if platform.system()!='Darwin':raise ValueError('macOS runtime extraction requires macOS build host')
  pkg=download(cache/'runtime-3.15.2' if (cache/'runtime-3.15.2').exists() else cache,MAC)
  result=subprocess.run(['/usr/sbin/pkgutil','--check-signature',str(pkg)],check=True,capture_output=True,text=True)
  if 'Python Software Foundation' not in result.stdout:raise ValueError('Unexpected package signer')
  expanded=pkg.parent/'expanded'
  if not expanded.exists():subprocess.run(['/usr/sbin/pkgutil','--expand-full',str(pkg),str(expanded)],check=True,capture_output=True)
  source=expanded/'Python_Framework.pkg/Payload/Versions/3.15';dest=ROOT/'runtime/mac/Python.framework/Versions/3.15'
  if dest.parent.parent.exists():shutil.rmtree(dest.parent.parent)
  def ignore(directory,names):return [n for n in names if n in ['__pycache__','site-packages','test','tests','idlelib','tkinter','turtledemo','ensurepip','config-3.15-darwin','Frameworks','include','share'] or n.startswith('._') or n.startswith('_tkinter.') or n.endswith('.a')]
  shutil.copytree(source,dest,symlinks=True,ignore=ignore)
  for p in dest.rglob('*'):
   if p.is_symlink() and not p.exists():p.unlink()
  framework=dest.parent.parent;(dest.parent/'Current').symlink_to('3.15');(framework/'Python').symlink_to('Versions/Current/Python');(framework/'Resources').symlink_to('Versions/Current/Resources')
  core=dest/'Python';machos=[]
  for p in dest.rglob('*'):
   if not p.is_file() or p.is_symlink():continue
   try:magic=p.open('rb').read(4)
   except OSError:continue
   if magic not in [b'\xca\xfe\xba\xbe',b'\xcf\xfa\xed\xfe',b'\xfe\xed\xfa\xcf',b'\xbe\xba\xfe\xca']:continue
   machos.append(p);deps=subprocess.check_output(['/usr/bin/otool','-L',str(p)],text=True)
   changes=[]
   for line in deps.splitlines():
    dep=line.strip().split(' (',1)[0]
    prefix='/Library/Frameworks/Python.framework/Versions/3.15/'
    if dep.startswith(prefix):
     target=dest/dep[len(prefix):];relative=os.path.relpath(target,p.parent);changes+=['-change',dep,'@loader_path/'+relative]
   if changes:subprocess.run(['/usr/bin/install_name_tool',*changes,str(p)],check=True,capture_output=True)
  for p in machos:
   result=subprocess.run(['/usr/bin/codesign','--force','--sign','-',str(p)],capture_output=True,text=True)
   if result.returncode:raise ValueError('Runtime signing: '+result.stderr[-600:])
  python=dest/'bin/python3.15';r=subprocess.run([str(python),'-I','-B','-c','import sys,ssl,ctypes,sqlite3,hashlib; print(sys.prefix)'],capture_output=True,text=True,check=True)
  if str(framework) not in r.stdout:raise ValueError('Runtime escaped its embedded framework')
 if args.platform in ['win','all']:
  archive=download(cache,WIN);dest=ROOT/'runtime/win'
  if dest.exists():shutil.rmtree(dest)
  dest.mkdir(parents=True)
  with zipfile.ZipFile(archive) as z:
   if z.testzip():raise ValueError('Invalid embedded archive')
   if any(Path(n).is_absolute() or '..' in Path(n).parts for n in z.namelist()):raise ValueError('Invalid runtime archive paths')
   z.extractall(dest)
  if (dest/'python.exe').read_bytes()[:2]!=b'MZ':raise ValueError('Windows runtime missing')
 records={name:{'filename':r[0],'sha256':r[1]} for name,r in [('mac',MAC),('win',WIN)]}
 (ROOT/'runtime-manifest.json').write_text(json.dumps({'python':'3.15.2','officialSource':'https://www.python.org/downloads/release/python-3152/','runtimes':records},indent=2)+'\n')
 print('PASS standalone runtime prepared; system Python unchanged')
if __name__=='__main__':main()
