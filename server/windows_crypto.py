"""Windows CNG adapters for the router's existing RSA/AES wire protocol."""
import ctypes,base64,struct

def rsa_numbers(pem):
 if not isinstance(pem,str) or len(pem)>8192 or not pem.startswith('-----BEGIN PUBLIC KEY-----'):raise ValueError('invalid_public_key')
 raw=base64.b64decode(''.join(pem.splitlines()[1:-1]),validate=True)
 def tlv(data,offset=0):
  if offset+2>len(data):raise ValueError('invalid_der')
  tag,n=data[offset],data[offset+1];start=offset+2
  if n&128:
   count=n&127
   if not 1<=count<=4 or start+count>len(data):raise ValueError('invalid_der')
   n=int.from_bytes(data[start:start+count],'big');start+=count
  end=start+n
  if end>len(data):raise ValueError('invalid_der')
  return tag,data[start:end],end
 tag,body,end=tlv(raw)
 if tag!=48 or end!=len(raw):raise ValueError('invalid_der')
 alg,algorithm,pos=tlv(body);bits,encoded,last=tlv(body,pos)
 if alg!=48 or bits!=3 or last!=len(body) or not encoded or encoded[0]!=0 or b'\x06\x09\x2a\x86\x48\x86\xf7\x0d\x01\x01\x01' not in algorithm:raise ValueError('rsa_key_required')
 tag,key,end=tlv(encoded[1:]);nt,n,pos=tlv(key);et,e,last=tlv(key,pos)
 if tag!=48 or end!=len(encoded)-1 or nt!=2 or et!=2 or last!=len(key):raise ValueError('invalid_rsa_key')
 n=n.lstrip(b'\0');e=e.lstrip(b'\0')
 if not 128<=len(n)<=1024 or not 1<=len(e)<=4 or int.from_bytes(e,'big')<3:raise ValueError('invalid_rsa_size')
 return n,e

def api():
 dll=ctypes.WinDLL('bcrypt.dll');H=ctypes.c_void_p;U=ctypes.c_ulong;W=ctypes.c_wchar_p;P=ctypes.POINTER
 signatures={'BCryptOpenAlgorithmProvider':[P(H),W,W,U],'BCryptCloseAlgorithmProvider':[H,U],'BCryptSetProperty':[H,W,H,U,U],'BCryptGetProperty':[H,W,H,U,P(U),U],'BCryptGenerateSymmetricKey':[H,P(H),H,U,H,U,U],'BCryptDestroyKey':[H],'BCryptImportKeyPair':[H,H,W,P(H),H,U,U],'BCryptEncrypt':[H,H,U,H,H,U,H,U,P(U),U],'BCryptDecrypt':[H,H,U,H,H,U,H,U,P(U),U]}
 for name,args in signatures.items():f=getattr(dll,name);f.argtypes=args;f.restype=ctypes.c_long
 return dll
def check(status):
 if status!=0:raise ValueError('native_crypto_failed')

def aes(data,key,iv,decrypt=False):
 if len(key)!=32 or len(iv)<16:raise ValueError('invalid_aes_parameters')
 dll=api();h=ctypes.c_void_p();k=ctypes.c_void_p();used=ctypes.c_ulong()
 check(dll.BCryptOpenAlgorithmProvider(ctypes.byref(h),'AES',None,0))
 try:
  mode=ctypes.create_unicode_buffer('ChainingModeCBC');check(dll.BCryptSetProperty(h,'ChainingMode',mode,ctypes.sizeof(mode),0))
  length=ctypes.c_ulong();check(dll.BCryptGetProperty(h,'ObjectLength',ctypes.byref(length),ctypes.sizeof(length),ctypes.byref(used),0))
  if not 1<=length.value<=65536:raise ValueError('invalid_crypto_size')
  obj=ctypes.create_string_buffer(length.value);rawkey=ctypes.create_string_buffer(key);check(dll.BCryptGenerateSymmetricKey(h,ctypes.byref(k),obj,length.value,rawkey,len(key),0))
  operation=dll.BCryptDecrypt if decrypt else dll.BCryptEncrypt;raw=ctypes.create_string_buffer(data);vector=ctypes.create_string_buffer(iv[:16])
  check(operation(k,raw,len(data),None,vector,16,None,0,ctypes.byref(used),1));out=ctypes.create_string_buffer(used.value);vector=ctypes.create_string_buffer(iv[:16])
  check(operation(k,raw,len(data),None,vector,16,out,len(out),ctypes.byref(used),1));return out.raw[:used.value]
 finally:
  if k.value:dll.BCryptDestroyKey(k)
  dll.BCryptCloseAlgorithmProvider(h,0)

def rsa_encrypt(value,pem):
 n,e=rsa_numbers(pem);blob=struct.pack('<6L',0x31415352,len(n)*8,len(e),len(n),0,0)+e+n
 dll=api();h=ctypes.c_void_p();k=ctypes.c_void_p();used=ctypes.c_ulong();check(dll.BCryptOpenAlgorithmProvider(ctypes.byref(h),'RSA',None,0))
 try:
  rawblob=ctypes.create_string_buffer(blob);check(dll.BCryptImportKeyPair(h,None,'RSAPUBLICBLOB',ctypes.byref(k),rawblob,len(blob),0))
  raw=ctypes.create_string_buffer(value);check(dll.BCryptEncrypt(k,raw,len(value),None,None,0,None,0,ctypes.byref(used),2));out=ctypes.create_string_buffer(used.value)
  check(dll.BCryptEncrypt(k,raw,len(value),None,None,0,out,len(out),ctypes.byref(used),2));return base64.b64encode(out.raw[:used.value]).decode()
 finally:
  if k.value:dll.BCryptDestroyKey(k)
  dll.BCryptCloseAlgorithmProvider(h,0)
