"""Create non-overwriting snapshot with SHA256 manifest and readback verification."""
import hashlib,zipfile,json,sys,pathlib,tempfile
root=pathlib.Path(sys.argv[1]); out=pathlib.Path(sys.argv[2]); files={str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.resolve()!=out.resolve()}; manifest={k:hashlib.sha256(v).hexdigest() for k,v in files.items()}
with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
 for k,v in files.items(): z.writestr(k,v)
 z.writestr('SHA256_MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 for k,h in manifest.items(): assert hashlib.sha256(z.read(k)).hexdigest()==h
 with tempfile.TemporaryDirectory() as d:
  z.extractall(d)
  for k,h in manifest.items(): assert hashlib.sha256((pathlib.Path(d)/k).read_bytes()).hexdigest()==h
print(f'Verified {len(files)} files: {out}')
