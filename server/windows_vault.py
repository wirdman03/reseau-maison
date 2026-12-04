"""Per-user Windows DPAPI storage, independent of browser-profile keys.

CryptProtectData/CryptUnprotectData use the current Windows account. No
machine-wide flag, prompt, plaintext fallback or persistent application key.
"""
from pathlib import Path
import ctypes,hashlib,hmac,json,os,re,secrets,sys

MAGIC=b'RM-DPAPI1\0'
PAYLOAD=b'RM-SECRET1\0'
LIMIT=200000
class Blob(ctypes.Structure):
 _fields_=[('size',ctypes.c_uint32),('data',ctypes.POINTER(ctypes.c_ubyte))]

def transform(data,reference,decrypt=False):
 if sys.platform!='win32':raise ValueError('windows_account_required')
 crypt=ctypes.WinDLL('crypt32',use_last_error=True);kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 pointer=ctypes.POINTER(Blob);flags=ctypes.c_uint32;void=ctypes.c_void_p
 crypt.CryptProtectData.argtypes=[pointer,ctypes.c_wchar_p,pointer,void,void,flags,pointer];crypt.CryptProtectData.restype=ctypes.c_int
 crypt.CryptUnprotectData.argtypes=[pointer,void,pointer,void,void,flags,pointer];crypt.CryptUnprotectData.restype=ctypes.c_int
 kernel.LocalFree.argtypes=[void];kernel.LocalFree.restype=void
 if not data or len(data)>LIMIT:raise ValueError('invalid_credential_size')
 raw=(ctypes.c_ubyte*len(data)).from_buffer_copy(data);source=Blob(len(data),raw)
 context=('org.reseaumaison.local/v1/'+reference).encode('ascii');entropy_raw=(ctypes.c_ubyte*len(context)).from_buffer_copy(context);entropy=Blob(len(context),entropy_raw);out=Blob()
 try:
  function=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
  description=None if decrypt else 'Reseau maison Local'
  if not function(ctypes.byref(source),description,ctypes.byref(entropy),None,None,1,ctypes.byref(out)):raise ValueError('windows_credential_protection_failed')
  if not 1<=out.size<=LIMIT:raise ValueError('invalid_credential_size')
  return ctypes.string_at(out.data,out.size)
 finally:
  ctypes.memset(raw,0,len(data))
  if out.data:
   ctypes.memset(out.data,0,out.size);kernel.LocalFree(out.data)

class WindowsVault:
 def __init__(self,directory):
  self.directory=Path(directory);self.memory={}
 def path(self,ref):
  if not isinstance(ref,str) or not re.fullmatch(r'vault:[a-f0-9]{32}',ref):raise ValueError('invalid_credential_reference')
  return self.directory/(ref[6:]+'.bin')
 def put(self,value,remember=False):
  if not isinstance(value,str) or len(value.encode('utf-8'))>50000:raise ValueError('invalid_credential_size')
  ref='vault:'+secrets.token_hex(16);path=self.path(ref)
  if not remember:self.memory[ref]=value;return ref
  plain=value.encode('utf-8');cipher=MAGIC+transform(PAYLOAD+hashlib.sha256(plain).digest()+plain,ref)
  self.directory.mkdir(parents=True,exist_ok=True,mode=0o700)
  if self.directory.is_symlink():raise ValueError('private_credential_directory_required')
  temp=path.with_suffix('.prepared-'+secrets.token_hex(8))
  try:
   with temp.open('xb') as file:file.write(cipher);file.flush();os.fsync(file.fileno())
   os.replace(temp,path)
  finally:temp.unlink(missing_ok=True)
  return ref
 def get(self,ref):
  path=self.path(ref)
  if ref in self.memory:return self.memory[ref]
  if path.is_symlink() or not path.is_file() or path.stat().st_size>LIMIT:raise ValueError('credential_reconnect_required')
  cipher=path.read_bytes()
  if not cipher.startswith(MAGIC):raise ValueError('credential_reconnect_required')
  raw=transform(cipher[len(MAGIC):],ref,True)
  if not raw.startswith(PAYLOAD) or len(raw)<len(PAYLOAD)+32:raise ValueError('invalid_credential_payload')
  digest=raw[len(PAYLOAD):len(PAYLOAD)+32];plain=raw[len(PAYLOAD)+32:]
  if not hmac.compare_digest(digest,hashlib.sha256(plain).digest()):raise ValueError('invalid_credential_payload')
  return plain.decode('utf-8')
 def delete(self,ref,remember=False):
  path=self.path(ref);self.memory.pop(ref,None)
  if remember:path.unlink(missing_ok=True)
