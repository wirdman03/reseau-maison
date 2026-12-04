"""Sanitized router configuration metadata; no SSID, key, MAC or credential output."""
from datetime import datetime,timezone
import ipaddress,re

def flag(value):
    return value if type(value) is bool else bool(value) if type(value) is int and value in (0,1) else None

def objects(payload):
    rows=payload.get('Object') if isinstance(payload,dict) else None
    if not isinstance(rows,list) or not rows or len(rows)>32 or not all(isinstance(r,dict) for r in rows):raise ValueError('configuration_contract')
    return rows

def wireless_profiles(payload):
    rows=objects(payload);out=[]
    for i,row in enumerate(rows):
        enabled,main,hidden=flag(row.get('wlEnable')),flag(row.get('MainSSID')),flag(row.get('wlHide'))
        isolation=[flag(row.get('IsolationEnable')),flag(row.get('X_ZYXEL_BssIdIsolation'))]
        isolated=True if True in isolation else False if isolation==[False,False] else None
        kind='main' if main is True else 'guest' if main is False and isolated is True else 'additional' if main is False and isolated is False else 'unknown'
        out.append({'id':'ssid-'+str(i+1),'index':i+1,'band':{'2.4GHz':'2,4 GHz','5GHz':'5 GHz'}.get(row.get('band')),'enabled':enabled,'hidden':hidden,'kind':kind})
    if not any(p['kind']=='main' for p in out):raise ValueError('main_profiles_missing')
    return out

def lan_ipv6(payload):
    rows=objects(payload);values=[flag(r.get('IPv6_LanEnable')) for r in rows]
    return True if True in values else False if all(v is False for v in values) else None

def segment(host,profiles=None):
    m=re.fullmatch(r'(?:Device\.)?WiFi\.SSID\.(\d+)\.?',str(host.get('Layer1Interface','')))
    if not m:return 'unknown'
    index=int(m[1]);profile=next((p for p in profiles or [] if p.get('index')==index),None)
    if profile:return profile['kind']
    return 'main' if index in (1,5) else 'guest' if index in (2,3,4,6,7,8) else 'unknown'

def host_addresses(host):
    values=[]
    for key in ['IPAddress','IPv6Address','IPAddress6','IPLinkLocalAddress6']:
        raw=host.get(key,'')
        if not isinstance(raw,str) or len(raw)>2048:continue
        for token in re.split(r'[,;\s]+',raw)[:8]:
            try:
                clean=re.sub(r'%[^/]+','',token)
                ip=ipaddress.ip_interface(clean).ip if '/' in clean else ipaddress.ip_address(clean)
            except ValueError:continue
            if ip.is_unspecified or ip.is_multicast or ip.is_loopback or getattr(ip,'ipv4_mapped',None):continue
            if ip.version==4 and not any(ip in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']):continue
            if str(ip) not in values:values.append(str(ip))
    return values[:12]

def summary(traffic,configuration,hosts):
    result={'configuration':configuration,'ipv6':{'status':'unavailable','lanEnabled':configuration.get('lanIPv6Enabled'),'wanEnabled':None,'wanAddressCount':None,'wanPrefixCount':None},'hostIPv6':{'status':'ok' if isinstance(hosts,list) else 'unavailable',**{key:0 if isinstance(hosts,list) else None for key in ['withAddress','linkLocal','uniqueLocal','global']}}}
    for row in hosts or []:
        ips=[]
        for value in row.get('ips',[]):
            try:
                ip=ipaddress.ip_address(value)
                if ip.version==6:ips.append(ip)
            except ValueError:pass
        if ips:result['hostIPv6']['withAddress']+=1
        for name,test in [('linkLocal',lambda ip:ip.is_link_local),('uniqueLocal',lambda ip:ip in ipaddress.ip_network('fc00::/7')),('global',lambda ip:ip.is_global)]:
            if any(test(ip) for ip in ips):result['hostIPv6'][name]+=1
    try:interfaces=traffic['Object'][0]['ipIface']
    except (KeyError,IndexError,TypeError):return result
    if not isinstance(interfaces,list) or len(interfaces)>32:return result
    wan=[r for r in interfaces if isinstance(r,dict) and r.get('Name')=='WAN' and flag(r.get('Enable')) is True and r.get('Status')=='Up']
    states=[flag(r.get('IPv6Enable')) for r in wan]
    counter=lambda name:sum(r[name] for r in wan) if wan and all(type(r.get(name)) is int and 0<=r[name]<=65536 for r in wan) else None
    result['ipv6'].update(status='ok',wanEnabled=True if True in states else False if states and all(v is False for v in states) else None,wanAddressCount=counter('IPv6AddressNumberOfEntries'),wanPrefixCount=counter('IPv6PrefixNumberOfEntries'))
    return result
