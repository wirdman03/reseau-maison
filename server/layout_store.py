"""Owner's shared display geometry. No credentials, devices or network changes."""
from pathlib import Path
from threading import Lock
from datetime import datetime, timezone
import json
import math
import os
import re
import tempfile

class LayoutConflict(Exception):
    def __init__(self, current):self.current=current

def geometry(value,max_nodes=150):
    if not isinstance(value,dict) or set(value)!={'type','version','nodes'} or value['type']!='reseau-live-layout' or type(value['version']) is not int or value['version']!=1 or not isinstance(value['nodes'],list) or len(value['nodes'])>max_nodes:raise ValueError('invalid_layout')
    nodes=[];seen=set()
    for node in value['nodes']:
        if not isinstance(node,dict) or set(node)!={'id','x','y','width','height'}:raise ValueError('invalid_node')
        ident=node['id']
        if not isinstance(ident,str) or not re.fullmatch(r'[a-zA-Z0-9_|:-]{1,160}',ident) or ident in seen or ident in {'__proto__','constructor','prototype'}:raise ValueError('invalid_id')
        for key,low,high in [('x',-10000,10000),('y',-10000,10000),('width',80,600),('height',60,700)]:
            n=node[key]
            if type(n) not in (int,float) or not math.isfinite(n) or not low<=n<=high:raise ValueError('invalid_geometry')
        seen.add(ident);nodes.append(dict(node))
    return {'type':'reseau-live-layout','version':1,'nodes':nodes}

def empty():return {'version':1,'revision':0,'updatedAt':None,'layout':{'type':'reseau-live-layout','version':1,'nodes':[]}}

class LayoutStore:
    def __init__(self,path=None,max_nodes=150):
        self.path=Path(path) if path else None;self.lock=Lock();self.memory=empty();self.max_nodes=max_nodes;self.max_bytes=262144 if max_nodes>150 else 65536
    def _read(self):
        if self.path is None:return json.loads(json.dumps(self.memory))
        if self.path.is_symlink():raise OSError('symlink_refused')
        try:
            with self.path.open('rb') as f:raw=f.read(self.max_bytes+1)
        except FileNotFoundError:return empty()
        if len(raw)>self.max_bytes:raise OSError('oversized_layout')
        try:value=json.loads(raw)
        except (ValueError,TypeError):raise OSError('invalid_layout_file') from None
        if not isinstance(value,dict) or set(value)!={'version','revision','updatedAt','layout'} or type(value['version']) is not int or value['version']!=1 or type(value['revision']) is not int or not 0<=value['revision']<2**53 or not (value['updatedAt'] is None or isinstance(value['updatedAt'],str)):raise OSError('invalid_store')
        try:return {**value,'layout':geometry(value['layout'],self.max_nodes)}
        except (ValueError,TypeError):raise OSError('invalid_layout_file') from None
    def read(self):
        with self.lock:return self._read()
    def _atomic(self,path,value):
        path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
        try:
            with os.fdopen(fd,'w') as f:
                os.fchmod(f.fileno(),0o600);json.dump(value,f,ensure_ascii=False,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
            os.replace(name,path)
        finally:
            try:os.unlink(name)
            except FileNotFoundError:pass
    def save(self,value,base_revision):
        clean=geometry(value,self.max_nodes)
        if type(base_revision) is not int or not 0<=base_revision<2**53:raise ValueError('invalid_revision')
        with self.lock:
            old=self._read()
            if base_revision!=old['revision']:raise LayoutConflict(old)
            if old['revision']>=2**53-1:raise ValueError('revision_limit')
            new={'version':1,'revision':old['revision']+1,'updatedAt':datetime.now(timezone.utc).isoformat(),'layout':clean}
            if self.path:
                if old['revision']:self._atomic(self.path.with_name(self.path.stem+'.previous.json'),old)
                self._atomic(self.path,new)
            else:self.memory=new
            return new
