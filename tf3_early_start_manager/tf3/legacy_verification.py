"""Read-only exact legacy byte-patch verification."""
from __future__ import annotations
import hashlib, zipfile, binascii, logging
from pathlib import Path
LOGGER=logging.getLogger('tf3_early_start_manager')
TARGET='gui/menu/new_game_react_util.tl'
VANILLA=b'local YearParams = {1900, 2020, 10}'
LEGACY=b'local YearParams = {1850, 2020, 10}'
RESOURCE=TARGET

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()

file_sha=sha

def verify_legacy(gui:Path,backup:Path,state:dict,exe_sha:str|None, *, trusted_build_sha:str|None=None):
 result=dict(gui_state='unknown',backup_present=backup.is_file(),backup_verified=False,patch_verified=False,
             recovery_available=False,reason='unverified')
 if not gui.is_file() or not backup.is_file():
  result['reason']='missing_file';return result
 try:
  with zipfile.ZipFile(gui) as current:
   data=current.read(TARGET)
  result['gui_state']='legacy_1850' if LEGACY in data else ('vanilla' if VANILLA in data else 'unknown')
  if result['gui_state']!='legacy_1850':
   result['reason']='not_legacy_1850';return result
  with zipfile.ZipFile(backup) as z:
   info=z.getinfo(TARGET);old=z.read(TARGET)
  if info.compress_type!=zipfile.ZIP_STORED or old.count(VANILLA)!=1:
   result['reason']='backup_not_vanilla';return result
  original_sha=sha(backup)
  if any(state.get(k) and str(state[k]).lower()!=original_sha for k in ('originalSha256','backupSha256')):
   result['reason']='backup_hash_conflict';return result
  result['backup_verified']=True
  new=old.replace(VANILLA,LEGACY,1)
  raw=bytearray(backup.read_bytes());pos=info.header_offset
  if raw[pos:pos+4]!=b'PK\x03\x04':raise ValueError('bad local header')
  n=int.from_bytes(raw[pos+26:pos+28],'little');extra=int.from_bytes(raw[pos+28:pos+30],'little')
  start=pos+30+n+extra
  if raw[pos+30:pos+30+n]!=TARGET.encode() or raw[start:start+len(old)]!=old:raise ValueError('payload mismatch')
  central=0
  while True:
   central=raw.find(b'PK\x01\x02',central)
   if central<0:raise ValueError('central entry missing')
   length=int.from_bytes(raw[central+28:central+30],'little')
   if raw[central+46:central+46+length]==TARGET.encode():break
   central+=4
  crc=binascii.crc32(new)&0xffffffff
  raw[start:start+len(old)]=new
  raw[pos+14:pos+18]=crc.to_bytes(4,'little')
  raw[central+16:central+20]=crc.to_bytes(4,'little')
  if hashlib.sha256(raw).hexdigest()!=sha(gui):
   result['reason']='legacy_transformation_mismatch';return result
  result['patch_verified']=True
  stored=state.get('tf3Executable')
  recorded=stored.get('sha256') if isinstance(stored,dict) else None
  if recorded and exe_sha and recorded.lower()==exe_sha.lower():
   result['recovery_available']=True;result['reason']='verified_legacy_same_executable'
  elif recorded and exe_sha:
   result['reason']='executable_changed'
  elif trusted_build_sha and exe_sha and trusted_build_sha.lower()==exe_sha.lower():
   result['recovery_available']=True;result['reason']='verified_legacy_trusted_build'
  else:result['reason']='patch_verified_build_identity_unavailable'
 except (OSError,KeyError,ValueError,zipfile.BadZipFile) as exc:
  result['reason']='verification_error_'+type(exc).__name__
 return result

def log_diagnostics(result,*,manager_version='1.1.1',build='unknown',state_format=None):
 LOGGER.info('[PATCH DIAGNOSTICS] version=%s build=%s state_format=%s backup_present=%s backup_verified=%s patch_verified=%s recovery_available=%s reason=%s',
             manager_version,build,state_format,result['backup_present'],result['backup_verified'],result['patch_verified'],result['recovery_available'],result['reason'])
