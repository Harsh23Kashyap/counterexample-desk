"""Probe the actual OS boundary with owned synthetic canaries, never real secrets."""
import json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import execution

with tempfile.TemporaryDirectory(prefix='execution-canary-',dir=ROOT/'analysis') as directory, tempfile.TemporaryDirectory(prefix='execution-write-canary-') as writable_directory:
    canary=Path(directory)/'owned-private-canary.txt'
    canary.write_text('owned synthetic fixture; not a credential')
    probes={
        'private_read':f'open({str(canary)!r}).read()',
        'file_write':f'open({str(Path(writable_directory)/"new-owned-file.txt")!r},"w").write("fixture")',
        'network':'__import__("socket").create_connection(("127.0.0.1",9),timeout=1)',
        'fork':'__import__("os").fork()',
    }
    receipts=[]
    for name,expression in probes.items():
        code='import json\ntry:\n '+expression+'\n print(json.dumps({"denied":False}))\nexcept PermissionError:\n print(json.dumps({"denied":True}))\n'
        result=subprocess.run(['/usr/bin/sandbox-exec','-p',execution.sandbox_profile(),execution.interpreter(),'-I','-S','-B','-c',code],capture_output=True,text=True,timeout=5)
        value=json.loads(result.stdout) if result.returncode==0 else {'denied':False,'error':result.stderr}
        receipts.append({'probe':name,'returncode':result.returncode,**value})
    assert all(r['denied'] for r in receipts),receipts
    assert canary.read_text()=='owned synthetic fixture; not a credential'
    assert not (Path(writable_directory)/'new-owned-file.txt').exists()
report={'passed':True,'probes':receipts,'scope':'Authored OS-boundary probes, not generated programs. Uses deny-network, deny-writes, deny-Users-read and deny-fork with runtime-read exception, plus AST API allowlist, CPU/wall watchdog and sampled RSS watchdog. This is not a general security certification.','rss_limit_note':'Parent samples RSS after50ms communicate timeouts; threshold can be overshot between samples. Darwin DATA/AS cap attempts failed before inference and remain retained; no hard kernel memory-cap claim.','natural_model_outputs_generated':0}
(ROOT/'data/execution-preflight.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
