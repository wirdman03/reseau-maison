"""Only a private parent-process pipe carries secrets to the OS-backed vault."""
from threading import Thread,Event,RLock
import json,secrets,sys

class PipeVault:
 def __init__(self):
  if hasattr(sys.stdin,'reconfigure'):sys.stdin.reconfigure(encoding='utf-8')
  self.memory={};self.pending={};self.lock=RLock();self.out=RLock();self.closed=Event()
  Thread(target=self._read,daemon=True).start()
 def emit(self,value):
  with self.out:sys.stdout.write(json.dumps(value,separators=(',',':'))+'\n');sys.stdout.flush()
 def _read(self):
  for line in sys.stdin:
   if len(line)>100000:continue
   try:v=json.loads(line)
   except ValueError:continue
   with self.lock:entry=self.pending.get(v.get('id')) if v.get('type')=='vault-result' else None
   if entry:entry['result']=v;entry['event'].set()
  self.closed.set()
 def request(self,op,key,value=None):
  ident=secrets.token_hex(16);entry={'event':Event()}
  with self.lock:self.pending[ident]=entry
  self.emit({'type':'vault','id':ident,'op':op,'key':key,**({'value':value} if value is not None else {})})
  try:
   if not entry['event'].wait(45):raise ValueError('credential_store_timeout')
   r=entry['result']
   if r.get('ok') is not True:raise ValueError('Le coffre du système est indisponible. Autorise son accès dans la fenêtre du système ou désactive la mémorisation et teste à nouveau.')
   return r.get('value')
  finally:
   with self.lock:self.pending.pop(ident,None)
 def put(self,value,remember=False):
  ref='vault:'+secrets.token_hex(16)
  if remember:self.request('set',ref,value)
  else:self.memory[ref]=value
  return ref
 def get(self,ref):
  if ref in self.memory:return self.memory[ref]
  value=self.request('get',ref)
  if not isinstance(value,str):raise ValueError('credential_reconnect_required')
  return value
 def delete(self,ref,remember=False):
  self.memory.pop(ref,None)
  if remember:self.request('delete',ref)

class MemoryVault:
 """Synthetic tests only; never used by the packaged desktop entrypoint."""
 def __init__(self):self.values={}
 def put(self,value,remember=False):
  ref='vault:'+secrets.token_hex(16);self.values[ref]=value;return ref
 def get(self,ref):
  if ref not in self.values:raise ValueError('credential_reconnect_required')
  return self.values[ref]
 def delete(self,ref,remember=False):self.values.pop(ref,None)
