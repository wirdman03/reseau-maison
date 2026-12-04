"""Zyxel NR5103 read-only collector. Passwords are used once, never saved.

Protocol follows the router's own public /static/js/app.js: RSA PKCS#1 v1.5,
AES-256 CBC PKCS7, and the two exact read-only client endpoints. Session cookies
and the AES key can optionally be retained in an owner-only session file.
No browser session is extracted.
"""
from datetime import datetime, timezone
from hashlib import sha256
from http.cookiejar import CookieJar
from pathlib import Path
from threading import RLock
import base64
import ctypes
import html
import ipaddress
import json
import os
import sys
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from router_session import RouterSession
from router_coverage import host_addresses,segment,wireless_profiles,lan_ipv6,summary as coverage_summary

MAC = r'(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}'
READ_PATHS = frozenset(['/getRSAPublickKey','/cgi-bin/WLANTable_handle','/cgi-bin/DAL?oid=lanhosts','/cgi-bin/DAL?oid=Traffic_Status','/cgi-bin/DAL?oid=wlan','/cgi-bin/DAL?oid=lan'])


class RouterError(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def aes(data, key, iv, decrypt=False):
    """macOS CommonCrypto, no secret in command arguments or files."""
    if len(key) != 32 or len(iv) < 16:
        raise RouterError('invalid_crypto_parameters')
    if sys.platform=='win32':
        from windows_crypto import aes as windows_aes
        return windows_aes(data,key,iv,decrypt)
    library = ctypes.CDLL('/usr/lib/system/libcommonCrypto.dylib')
    call = library.CCCrypt
    call.argtypes = [ctypes.c_uint,ctypes.c_uint,ctypes.c_uint,ctypes.c_void_p,ctypes.c_size_t,
                     ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.c_void_p,ctypes.c_size_t,
                     ctypes.POINTER(ctypes.c_size_t)]
    call.restype = ctypes.c_int
    out = ctypes.create_string_buffer(len(data)+32)
    used = ctypes.c_size_t()
    result = call(1 if decrypt else 0,0,1,key,len(key),iv[:16],data,len(data),out,len(out),ctypes.byref(used))
    if result != 0:
        raise RouterError('invalid_crypto_response')
    return out.raw[:used.value]


def rsa_encrypt(value, pem):
    if sys.platform=='win32':
        from windows_crypto import rsa_encrypt as windows_rsa
        return windows_rsa(value,pem)
    if not isinstance(pem,str) or not pem.startswith('-----BEGIN PUBLIC KEY-----') or len(pem)>8192:
        raise RouterError('public_key_required')
    with tempfile.TemporaryDirectory(prefix='reseau-router-public-') as directory:
        path = Path(directory)/'public.pem';path.write_text(pem);path.chmod(0o600)
        result = subprocess.run(['/usr/bin/openssl','pkeyutl','-encrypt','-pubin','-inkey',str(path),
            '-pkeyopt','rsa_padding_mode:pkcs1'],input=value,capture_output=True,check=True,timeout=3)
    return base64.b64encode(result.stdout).decode()


def text(value, limit=100):
    return ''.join(c for c in html.unescape(str(value or '')) if c.isprintable())[:limit]


def clients(stations, hosts, profiles=None):
    if not isinstance(stations,list) or not stations or not isinstance(stations[0],dict):
        raise RouterError('invalid_station_table')
    if 'result' not in stations[0] or 'result5' not in stations[0]:
        raise RouterError('incomplete_station_table')
    try:
        entries = hosts['Object'][0]['lanhosts']
    except (KeyError,IndexError,TypeError):
        raise RouterError('invalid_host_table') from None
    if not isinstance(entries,list) or len(entries)>1024:
        raise RouterError('host_table_too_large')
    names = {str(h.get('PhysAddress','')).lower():h for h in entries if isinstance(h,dict)}
    found = {}
    for field,band in [('result','2,4 GHz'),('result5','5 GHz')]:
        raw = stations[0][field]
        if not isinstance(raw,str) or len(raw)>200_000:
            raise RouterError('invalid_station_table')
        raw = raw.replace('\\n',' ').replace('\\t',' ')
        matches = re.findall(MAC,raw)
        parsed = re.findall(r'('+MAC+r')\s+(\d+(?:\.\d+)?)\s+(-?\d+)\s+(\d+)\s+(\d+)',raw)
        if len(matches)!=len(parsed) or not matches and raw.strip() and not re.search(r'RSSI|MAC',raw,re.I):
            raise RouterError('unrecognized_station_table')
        for mac,rate,rssi,snr,level in parsed:
            mac=mac.lower();host=names.get(mac,{})
            ips=host_addresses(host)
            name=text(host.get('curHostName') or host.get('HostName') or host.get('DeviceName'))
            row=found.setdefault(mac,{'id':'wifi-'+sha256(mac.encode()).hexdigest()[:20],
                'name':name or 'Appareil Wi-Fi · '+mac[-5:].upper(),'kind':'device','source':'wifi',
                'ips':ips,'scope':'home','online':True,'state':'associated','bands':[],
                'checkedAt':datetime.now(timezone.utc).isoformat(),'evidence':'Association Wi-Fi présente dans la table de stations du Zyxel.'})
            row['bands'].append(band)
            row['networkSegment']=segment(host,profiles)
    if len(found)>256:raise RouterError('station_table_too_large')
    return sorted(found.values(),key=lambda r:r['name'].casefold())

def host_clients(payload, profiles=None):
    try:entries=payload['Object'][0]['lanhosts']
    except (KeyError,IndexError,TypeError):raise RouterError('invalid_host_table') from None
    if not isinstance(entries,list) or len(entries)>1024:raise RouterError('host_table_too_large')
    found={}
    for host in entries:
        if not isinstance(host,dict):continue
        mac=str(host.get('PhysAddress') or host.get('MAC') or '').lower()
        if not re.fullmatch(MAC,mac):continue
        ident=sha256(mac.encode()).hexdigest()[:20];kind=host.get('X_ZYXEL_ConnectionType');transport='ethernet' if kind=='Ethernet' else 'wifi' if kind in ('Wi-Fi 2.4GHz','Wi-Fi 5GHz') else 'unknown'
        ips=host_addresses(host)
        active=host.get('Active');measured=type(active) is bool or type(active) is int and active in (0,1)
        found[ident]={'id':'router-'+ident,'hardwareId':'mac-'+ident,'name':text(host.get('curHostName') or host.get('HostName') or host.get('DeviceName')) or 'Appareil référencé par le modem','kind':'device','source':'routerClients','sources':['routerClients'],'ips':ips,'scope':'home','connectionType':transport,'networkSegment':segment(host,profiles),'online':bool(active) if measured else False,'presenceMeasured':measured,'state':'online' if measured and active else 'offline' if measured else 'reported','checkedAt':datetime.now(timezone.utc).isoformat(),'evidence':'Client référencé dans la table du Zyxel ; un bail DHCP seul ne confirme pas la présence actuelle.'}
    return list(found.values())


def radio_counters(payload):
    """Same bridge-port -> main SSID -> radio association used by Zyxel's LAN traffic UI."""
    try:
        obj=payload['Object'][0];ports=obj['bridgingPT'];stats=obj['bridgingStatus'];ssids=obj['wifiSsid'];radios=obj['wifiRadio']
    except (KeyError,IndexError,TypeError):return []
    if not all(isinstance(x,list) and len(x)<=256 for x in [ports,stats,ssids,radios]):return []
    found=[]
    for index,port in enumerate(ports):
        if not isinstance(port,dict) or index>=len(stats) or not isinstance(stats[index],dict):continue
        ref=re.fullmatch(r'(?:Device\.)?WiFi\.SSID\.(\d+)\.?',str(port.get('LowerLayers','')))
        if not ref:continue
        ssid_index=int(ref[1])-1
        if not 0<=ssid_index<len(ssids) or not isinstance(ssids[ssid_index],dict):continue
        ssid=ssids[ssid_index]
        if ssid.get('X_ZYXEL_MainSSID') not in (1,True,'1'):continue
        ref=re.fullmatch(r'(?:Device\.)?WiFi\.Radio\.(\d+)\.?',str(ssid.get('LowerLayers','')))
        if not ref:continue
        radio_index=int(ref[1])-1
        if not 0<=radio_index<len(radios) or not isinstance(radios[radio_index],dict):continue
        band={'2.4GHz':'2,4 GHz','5GHz':'5 GHz'}.get(radios[radio_index].get('OperatingFrequencyBand'))
        if not band:continue
        found.append({'id':'ssid-'+str(ssid_index+1)+'-port-'+str(index+1),'name':'Wi-Fi principal '+band,
                      'tx':stats[index].get('BytesSent'),'rx':stats[index].get('BytesReceived')})
    return found


class Zyxel:
    def __init__(self, origin, session_path=None):
        from urllib.parse import urlsplit
        parsed=urlsplit(origin)
        address=ipaddress.ip_address(parsed.hostname or '')
        if parsed.scheme not in ('http','https') or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ('','/') or address.is_multicast or address.is_unspecified:raise ValueError('explicit_router_origin_required')
        origin=origin.rstrip('/')
        self.origin=origin;self.lock=RLock();self.key=None;self.jar=None;self.opener=None
        self.connected_at=None;self.last_attempt=0;self.cached=None;self.cached_at=0;self.coverage_cache=None;self.coverage_at=0
        self.session=RouterSession(session_path);self.remember=False;self.session_problem=False;self.session_created=None
        try:
            restored=self.session.load()
            if restored:
                self.key,self.jar,self.session_created=restored;self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(self.jar));self.remember=True
        except Exception:self.session_problem=True

    def status(self):
        connected=self.connected_at is not None
        return {'connected':connected,'requiresLogin':not connected,
                'connectedAt':self.connected_at,'passwordStored':False,'sessionPersistence':'private-file' if self.remember else 'process-memory','sessionProblem':self.session_problem,'sessionPersistenceAvailable':self.session.path is not None}

    def disconnect(self, forget=True):
        with self.lock:
            self.key=None;self.jar=None;self.opener=None;self.connected_at=None;self.cached=None;self.coverage_cache=None
            if forget:self.session.clear();self.remember=False;self.session_created=None

    def _request(self, path, payload=None):
        if not(path in READ_PATHS and payload is None or path=='/UserLogin' and payload is not None):
            raise RouterError('router_operation_not_allowed')
        headers={'Accept':'application/json','X-Requested-With':'XMLHttpRequest',
                 'If-Modified-Since':'Thu, 01 Jun 1970 00:00:00 GMT','Referer':self.origin+'/'}
        body=None
        if payload is not None:
            body=json.dumps(payload,separators=(',',':')).encode()
            headers['Content-Type']='application/x-www-form-urlencoded; charset=UTF-8'
        request=urllib.request.Request(self.origin+path,data=body,headers=headers)
        with self.opener.open(request,timeout=4) as response:
            raw=response.read(1_000_001)
        if len(raw)>1_000_000:raise RouterError('router_response_too_large')
        value=json.loads(raw)
        if isinstance(value,dict) and 'content' in value and 'iv' in value:
            value=json.loads(aes(base64.b64decode(value['content'],validate=True),self.key,
                                 base64.b64decode(value['iv'],validate=True),decrypt=True))
        return value

    def connect(self, username, password, remember_session=False):
        if not isinstance(username,str) or not isinstance(password,str) or not 1<=len(username)<=80 or not 1<=len(password)<=512:
            raise RouterError('invalid_credentials_format')
        with self.lock:
            if time.monotonic()-self.last_attempt<30:raise RouterError('login_rate_limit')
            if type(remember_session) is not bool:raise RouterError('invalid_persistence_choice')
            self.last_attempt=time.monotonic();self.disconnect();self.remember=remember_session;self.session_problem=False
            self.jar=CookieJar();self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPCookieProcessor(self.jar))
            try:
                public=self._request('/getRSAPublickKey')['RSAPublicKey']
                self.key=os.urandom(32);iv=os.urandom(32)
                data={'Input_Account':username,'Input_Passwd':base64.b64encode(password.encode()).decode(),
                      'currLang':'en','RememberPassword':0,'SHA512_password':False}
                encrypted={'content':base64.b64encode(aes(json.dumps(data,separators=(',',':')).encode(),self.key,iv)).decode(),
                           'iv':base64.b64encode(iv).decode(),
                           'key':rsa_encrypt(base64.b64encode(self.key),public)}
                self._request('/UserLogin',encrypted)
                # A login response alone is not proof of access to station data.
                self.cached=self._read();self.cached_at=time.monotonic()
                self.connected_at=datetime.now(timezone.utc).isoformat()
                self.session_created=self.connected_at
                if self.remember:
                    try:self.session.save(self.key,self.jar,self.session_created)
                    except Exception:self.remember=False;self.session_problem=True
                return self.status()
            except Exception:
                self.disconnect();raise RouterError('router_login_failed') from None

    def _coverage_configuration(self):
        if self.coverage_cache is not None and time.monotonic()-self.coverage_at<(300 if self.coverage_cache['status']=='ok' else 30):return self.coverage_cache
        value={'status':'partial','checkedAt':datetime.now(timezone.utc).isoformat(),'profiles':[],'lanIPv6Enabled':None}
        try:value['profiles']=wireless_profiles(self._request('/cgi-bin/DAL?oid=wlan'))
        except Exception:pass
        try:value['lanIPv6Enabled']=lan_ipv6(self._request('/cgi-bin/DAL?oid=lan'))
        except Exception:pass
        if value['profiles'] and value['lanIPv6Enabled'] is not None:value['status']='ok'
        self.coverage_cache=value;self.coverage_at=time.monotonic();return value

    def _read(self):
        configuration=self._coverage_configuration();profiles=configuration['profiles']
        try:stations=self._request('/cgi-bin/WLANTable_handle')
        except urllib.error.HTTPError as error:
            if error.code in (401,403):raise
            stations=None
        except Exception:stations=None
        available=True
        try:hosts=self._request('/cgi-bin/DAL?oid=lanhosts');host_rows=host_clients(hosts,profiles)
        except urllib.error.HTTPError as error:
            if error.code in (401,403):raise
            hosts={'Object':[{'lanhosts':[]}]};host_rows=[];available=False
        except Exception:hosts={'Object':[{'lanhosts':[]}]};host_rows=[];available=False
        try:rows=clients(stations,hosts,profiles);associated=True
        except Exception:rows=[];associated=False
        if not associated and not available:raise RouterError('router_tables_unavailable')
        # This optional exact GET is read-only. Its failure never erases valid station observations.
        try:traffic=self._request('/cgi-bin/DAL?oid=Traffic_Status');radios=radio_counters(traffic)
        except Exception:traffic={};radios=[]
        return {'rows':rows,'hosts':host_rows,'coverage':coverage_summary(traffic,configuration,host_rows if available else None),'hostTableAvailable':available,'associationSnapshot':associated,'radioCounters':radios,'_trafficSampledAt':time.monotonic(),
                'trafficScope':'SSID principaux du Zyxel, global par bande ; pas par appareil.',
                'notice':'Associations courantes 2,4 et 5 GHz signalées par le Zyxel ; ne couvre pas un autre point d’accès indépendant.'}

    def read(self):
        with self.lock:
            if self.opener is None or self.key is None:raise RouterError('router_login_required')
            if self.cached is not None and time.monotonic()-self.cached_at<3:return self.cached
            try:
                self.cached=self._read();self.cached_at=time.monotonic();self.connected_at=self.connected_at or datetime.now(timezone.utc).isoformat()
                if self.remember:
                    try:self.session.save(self.key,self.jar,self.session_created)
                    except Exception:self.session_problem=True
                return self.cached
            except urllib.error.HTTPError as error:
                if error.code in (401,403):self.disconnect()
                raise RouterError('router_source_unavailable') from None
            except Exception:
                raise RouterError('router_source_unavailable') from None
