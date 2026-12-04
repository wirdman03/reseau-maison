from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess,sys,unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'server'))
from windows_vault import WindowsVault,MAGIC
@unittest.skipUnless(sys.platform=='win32','Native Windows account required')
class WindowsCredentials(unittest.TestCase):
 def test_memory_stays_in_memory(self):
  with TemporaryDirectory() as directory:
   store=WindowsVault(directory);ref=store.put('SYNTHETIC_WINDOWS_CREDENTIAL',False);self.assertEqual(store.get(ref),'SYNTHETIC_WINDOWS_CREDENTIAL');self.assertEqual(list(Path(directory).iterdir()),[])
 def test_dpapi_survives_a_new_process_without_browser_state(self):
  with TemporaryDirectory() as directory:
   store=WindowsVault(directory);ref=store.put('SYNTHETIC_WINDOWS_CREDENTIAL',True);raw=store.path(ref).read_bytes();self.assertTrue(raw.startswith(MAGIC));self.assertNotIn(b'SYNTHETIC_WINDOWS_CREDENTIAL',raw)
   self.assertEqual(WindowsVault(directory).get(ref),'SYNTHETIC_WINDOWS_CREDENTIAL')
   code="import sys;sys.path.insert(0,sys.argv[1]);from windows_vault import WindowsVault;assert WindowsVault(sys.argv[2]).get(sys.argv[3])=='SYNTHETIC_WINDOWS_CREDENTIAL'"
   result=subprocess.run([sys.executable,'-I','-B','-c',code,str(ROOT/'server'),directory,ref],capture_output=True,timeout=10);self.assertEqual(result.returncode,0)
   store.delete(ref,True);self.assertFalse(store.path(ref).exists())
 def test_swapped_or_modified_cipher_and_invalid_reference_are_refused(self):
  with TemporaryDirectory() as directory:
   store=WindowsVault(directory);ref=store.put('SYNTHETIC_WINDOWS_CREDENTIAL',True);other=store.put('SECOND_SYNTHETIC_CREDENTIAL',True);store.path(other).write_bytes(store.path(ref).read_bytes())
   with self.assertRaises(ValueError):store.get(other)
   data=bytearray(store.path(ref).read_bytes());data[-1]^=1;store.path(ref).write_bytes(data)
   with self.assertRaises(ValueError):store.get(ref)
   with self.assertRaises(ValueError):store.get('vault:../../outside')
