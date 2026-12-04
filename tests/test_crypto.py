from pathlib import Path
from unittest.mock import patch
import base64,json,sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'server'))
from zyxel import aes,rsa_encrypt,Zyxel,RouterError
from windows_crypto import rsa_numbers
FIXTURE=json.loads((ROOT/'tests/fixture-rsa.json').read_text())
def decrypt_rsa(value):
 raw=pow(int.from_bytes(base64.b64decode(value),'big'),int(FIXTURE['d']),int(FIXTURE['n'])).to_bytes(256,'big')
 if not raw.startswith(b'\0\2') or raw.index(b'\0',2)<10:raise AssertionError('PKCS1 padding')
 return raw.split(b'\0',2)[2]
class Crypto(unittest.TestCase):
 def test_aes_known_vector_and_padding(self):
  key=bytes.fromhex('603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4');iv=bytes(range(16));plain=bytes.fromhex('6bc1bee22e409f96e93d7e117393172a')
  encrypted=aes(plain,key,iv);self.assertEqual(encrypted[:16].hex(),'f58c4c04d6e5f1ba779eabfb5f7bfbd6');self.assertEqual(aes(encrypted,key,iv,True),plain)
  self.assertEqual(aes(aes(b'',key,iv),key,iv,True),b'')
 def test_rsa_roundtrip_and_strict_public_key(self):
  n,e=rsa_numbers(FIXTURE['public']);self.assertEqual(int.from_bytes(n,'big'),int(FIXTURE['n']));self.assertEqual(int.from_bytes(e,'big'),65537)
  self.assertEqual(decrypt_rsa(rsa_encrypt(b'fixture-only',FIXTURE['public'])),b'fixture-only')
  for invalid in ['not a key',FIXTURE['public'][:60],FIXTURE['public'].replace('PUBLIC','PRIVATE')]:
   with self.assertRaises((ValueError,IndexError)):rsa_numbers(invalid)
 def test_encrypted_box_login_reads_only_fixed_endpoints_and_forgets_password(self):
  box=Zyxel('http://127.0.0.1:12345');calls=[]
  def request(path,payload=None):
   calls.append(path)
   if path=='/getRSAPublickKey':return {'RSAPublicKey':FIXTURE['public']}
   if path=='/UserLogin':
    key=base64.b64decode(decrypt_rsa(payload['key']));value=json.loads(aes(base64.b64decode(payload['content']),key,base64.b64decode(payload['iv']),True))
    self.assertEqual(base64.b64decode(value['Input_Passwd']),b'FAKE_PASSWORD');return {'result':'ZCFG_SUCCESS'}
   if path=='/cgi-bin/WLANTable_handle':return [{'result':'','result5':'AA:BB:CC:DD:EE:01 130 -55 35 4'}]
   if path=='/cgi-bin/DAL?oid=lanhosts':return {'Object':[{'lanhosts':[{'PhysAddress':'AA:BB:CC:DD:EE:01','IPAddress':'192.0.2.44','Active':True,'HostName':'Ordinateur fictif'}]}]}
   return {'Object':[{}]}
  with patch.object(box,'_request',side_effect=request):box.connect('fixture','FAKE_PASSWORD');self.assertEqual(len(box.read()['rows']),1)
  self.assertNotIn('FAKE_PASSWORD',repr(box.__dict__));self.assertFalse(box.status()['passwordStored'])
  self.assertEqual(calls,['/getRSAPublickKey','/UserLogin','/cgi-bin/DAL?oid=wlan','/cgi-bin/DAL?oid=lan','/cgi-bin/WLANTable_handle','/cgi-bin/DAL?oid=lanhosts','/cgi-bin/DAL?oid=Traffic_Status'])
  with self.assertRaises(RouterError):box._request('/settings',{})
if __name__=='__main__':unittest.main()
