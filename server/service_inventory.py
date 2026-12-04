"""Bounded service inventory: published Docker ports and launchd listeners only.

Never reads environments, arguments, container files, volumes or HTTP bodies.
TCP availability is deliberately not application health or user activity.
"""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from threading import RLock
import ipaddress, json, os, re, socket, subprocess, tempfile
import platform,shutil

DOCKER_FORMAT = '{"name":{{json .Names}},"ports":{{json .Ports}},"project":{{json (.Label "com.docker.compose.project")}},"service":{{json (.Label "com.docker.compose.service")}}}'
DB_PORTS = {5432, 6379, 3306, 27017, 11211}
HELPER = re.compile(r'(?:^|[-_])(?:postgres(?:ql)?|redis|valkey|mysql|mariadb|mongo|tailscale|caddy|traefik|machine[-_]learning)(?:$|[-_])', re.I)
def stamp(): return datetime.now(timezone.utc).isoformat()
def clean(value): return ''.join(c for c in str(value or '') if c.isprintable())[:100]
def stable(host, source, key): return 'discovered-'+sha256((host+'|'+source+'|'+key).encode()).hexdigest()[:20]
def run(argv):
    result=subprocess.run(argv,capture_output=True,check=True,timeout=5)
    if len(result.stdout)>500000: raise ValueError('inventory_too_large')
    return result.stdout.decode('utf-8','strict')
def tcp(port):
    try:
        with socket.create_connection(('127.0.0.1',port),timeout=.3): return True
    except OSError: return False

def published(value):
    result=[]
    for item in str(value or '').split(',')[:64]:
        m=re.fullmatch(r'\s*(\[[0-9a-fA-F:]+\]|[0-9a-fA-F.:]+):(\d+)->(\d+)/tcp\s*',item)
        if not m: continue
        try: ipaddress.ip_address(m[1].strip('[]'))
        except ValueError: continue
        port,target=int(m[2]),int(m[3])
        if 1<=port<=65535 and 1<=target<=65535 and target not in DB_PORTS:
            result.append(port)
    return sorted(set(result))

def docker_rows(records, host, known_ports=(), ignored=(), probe=None, aliases=None):
    result=[]; aliases=aliases or {}
    for item in records[:128]:
        name=item.get('name','')
        if not isinstance(name,str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}',name): continue
        if name in ignored or HELPER.search(name): continue
        ports=published(item.get('ports'))
        if not ports or set(ports)&set(known_ports): continue
        # One service per Compose service, not per ephemeral container ID.
        project,service=item.get('project') or '',item.get('service') or ''
        key=project+'/'+service if project and service else name
        samples=[probe(p) for p in ports[:8]] if probe else []
        if not probe and isinstance(item.get('respondingPorts'),list):samples=[p in item['respondingPorts'] for p in ports]
        reachable=True if True in samples else None if not samples or None in samples else False
        result.append({'id':stable(host,'docker',key),'name':clean(aliases.get(name) or name),'hostId':host,
            'ports':ports,'reachable':reachable,'method':'TCP' if samples else 'Docker','httpStatus':None,
            'discovered':True,'provider':'docker:'+host,'checkedAt':stamp(),'discoveryState':'observed',
            'detail':'Port TCP publié répond ; fonctionnement applicatif non qualifié' if reachable else 'Port TCP publié sans réponse' if reachable is False else 'Port publié par Docker ; disponibilité TCP non mesurée',
            'evidence':'Ports publiés par le moteur Docker de cet hôte. Aucun débit ni utilisateur déduit.'})
    # Replicas of one Compose service produce a single card and union of ports.
    merged={}
    for row in result:
        if row['id'] in merged:
            old=merged[row['id']];old['ports']=sorted(set(old['ports']+row['ports']));old['reachable']=old['reachable'] or row['reachable']
        else: merged[row['id']]=row
    return list(merged.values())

def native_rows(listeners, jobs, host, known_ports=(), ignored=(), probe=tcp, aliases=None):
    labels={}
    for line in jobs.splitlines()[:4096]:
        parts=line.split()
        if len(parts)==3 and parts[0].isdigit() and re.fullmatch(r'(?:app|fr|org|net|io|com)\.[\w.-]{1,150}',parts[2]) and not parts[2].startswith('com.apple.'):
            labels[int(parts[0])]=parts[2]
    ports={};pid=None
    for line in listeners.splitlines()[:16000]:
        if line.startswith('p') and line[1:].isdigit(): pid=int(line[1:])
        elif line.startswith('n') and pid in labels:
            m=re.fullmatch(r'(?:\*|\[[0-9a-fA-F:]+\]|[0-9a-fA-F.:]+):(\d+)',line[1:])
            if m and 1<=int(m[1])<=65535 and int(m[1]) not in DB_PORTS: ports.setdefault(labels[pid],set()).add(int(m[1]))
    result=[]
    for label,values in sorted(ports.items())[:128]:
        if label in ignored or set(values)&set(known_ports): continue
        samples=[probe(p) for p in sorted(values)[:8]];reachable=True if True in samples else None if None in samples else False
        result.append({'id':stable(host,'launchd',label),'name':clean((aliases or {}).get(label) or label),'hostId':host,'ports':sorted(values),
            'reachable':reachable,'method':'TCP','httpStatus':None,'discovered':True,'provider':'launchd:'+host,
            'checkedAt':stamp(),'discoveryState':'observed','detail':'Port TCP répond ; fonctionnement applicatif non qualifié' if reachable else 'Port TCP sans réponse' if reachable is False else 'Disponibilité TCP non mesurée',
            'evidence':'Listener TCP associé au PID du service launchd sur cet hôte. Aucun argument, contenu ni utilisateur lu.'})
    return result

class ServiceRegistry:
    def __init__(self,path=None):
        self.path=Path(path) if path else None;self.lock=RLock();self.rows={}
        if self.path and self.path.exists():
            if self.path.is_symlink() or (os.name!='nt' and self.path.stat().st_mode&0o077) or self.path.stat().st_size>500000: raise ValueError('private_inventory_required')
            value=json.loads(self.path.read_text())
            if value.get('version')!=1 or not isinstance(value.get('rows'),list) or len(value['rows'])>128: raise ValueError('invalid_inventory')
            for row in value['rows']:
                if not re.fullmatch(r'discovered-[a-f0-9]{20}',row.get('id','')): raise ValueError('invalid_service_identity')
                self.rows[row['id']]=row
    def update(self,provider,rows,available=True):
        with self.lock:
            if available:
                ids={r['id'] for r in rows}
                for old in self.rows.values():
                    if old['provider']==provider and old['id'] not in ids:
                        old.update(reachable=False,discoveryState='not-observed',checkedAt=stamp(),detail='Service absent du dernier inventaire sain ; carte conservée')
                for row in rows:
                    if row['id'] in self.rows or len(self.rows)<128:self.rows[row['id']]={**row,'firstSeenAt':self.rows.get(row['id'],{}).get('firstSeenAt',row['checkedAt'])}
                self.save()
            return [{**r,**({} if available else {'reachable':None,'discoveryState':'unknown','detail':'Source indisponible ; dernière identification conservée'})} for r in self.rows.values() if r['provider']==provider]
    def save(self):
        if not self.path:return
        if self.path.is_symlink():raise ValueError('symlink_refused')
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        fd,name=tempfile.mkstemp(prefix='.service-inventory.',dir=self.path.parent)
        try:
            with os.fdopen(fd,'w') as f:
                if os.name!='nt':os.fchmod(f.fileno(),0o600)
                json.dump({'version':1,'rows':list(self.rows.values())},f,ensure_ascii=False);f.write('\n');f.flush();os.fsync(f.fileno())
            os.replace(name,self.path)
        finally:
            if os.path.exists(name):os.unlink(name)

def inventory_document(source,state,profile,references=()):
    """Opt-in local reader; remote readers publish the same v2 document as JSON."""
    from network_contract import declarations,identifier
    cid=identifier(source['id']);host=identifier(source['hostId'])
    target=next((e for e in [*declarations(profile),*references] if e['id']==host and e['type']=='host'),None)
    if not target:raise ValueError('declared_execution_host_required')
    engines=source.get('engines',['docker'])
    if not engines or any(k not in ['docker','launchd'] for k in engines):raise ValueError('inventory_engines_required')
    registry=ServiceRegistry(Path(state)/('service-inventory-'+sha256(cid.encode()).hexdigest()[:20]+'.json'))
    known=set()
    from urllib.parse import urlsplit
    for s in profile.get('services',[]):
        if s.get('hostId')!=host:continue
        for key in ['healthUrl','url']:
            try:
                u=urlsplit(s.get(key,''));p=u.port or (443 if u.scheme=='https' else 80 if u.scheme=='http' else None)
                if u.hostname in ['localhost','127.0.0.1','::1',*target.get('ips',[])] and p:known.add(p)
            except ValueError:pass
    found=[];coverage=[];budget=[0]
    def probe(port):
        if budget[0]>=32:return None
        budget[0]+=1;return tcp(port)
    for kind in engines:
        provider=kind+':'+host;available=True
        try:
            if kind=='docker':
                binary=source.get('binary') or shutil.which('docker')
                if not binary:raise ValueError('docker_missing')
                records=[json.loads(line) for line in run([binary,'ps','--format',DOCKER_FORMAT]).splitlines() if line]
                rows=docker_rows(records,host,known,source.get('ignoreContainers',[]),probe,source.get('aliases',{}))
            else:
                if platform.system()!='Darwin':raise ValueError('launchd_requires_macos')
                rows=native_rows(run(['/usr/sbin/lsof','-nP','-iTCP','-sTCP:LISTEN','-Fpnc']),run(['/bin/launchctl','list']),host,known,source.get('ignoreJobs',[]),probe,source.get('aliases',{}))
        except Exception:rows=[];available=False
        found.extend(registry.update(provider,rows,available));coverage.append(kind+': '+('disponible' if available else 'indisponible'))
    at=stamp();entities=[]
    for row in found:
        entities.append({'id':cid+':'+row['id'],'type':'service','name':row['name'],'hostId':host,'siteId':target.get('siteId'),
            'kind':'server','presence':'online' if row['reachable'] is True else 'offline' if row['reachable'] is False else 'unknown',
            'checkedAt':at,'description':row['detail'],'health':{'reachable':row['reachable'],'method':'TCP','detail':row['detail'],'discovered':True},'provider':'Inventaire '+row['provider'].split(':')[0]})
    return {'version':2,'checkedAt':at,'completeSnapshot':all(c.endswith('disponible') and not c.endswith('indisponible') for c in coverage),
        'entities':entities,'links':[],'observations':[],'accounts':[],
        'capabilities':{'identity':{'state':'partial','reason':'; '.join(coverage)},'presence':{'state':'partial','reason':'Réponse TCP locale, pas un contrôle applicatif.'},'traffic':{'state':'unavailable','reason':'Inventaire sans compteurs.'},'usage':{'state':'unavailable','reason':'Inventaire sans utilisateurs ni sessions.'}}}
