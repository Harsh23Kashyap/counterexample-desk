"""Run approved Python explanations with bounded resources and a macOS sandbox."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import time

MODULES = {'re','math','collections','itertools','functools','statistics','typing'}
ATTRIBUTES = set('split rsplit splitlines strip lstrip rstrip replace lower upper casefold capitalize title startswith endswith find rfind index rindex count join isalpha isalnum isdigit isdecimal isnumeric isspace isupper islower removeprefix removesuffix get items keys values setdefault update pop popitem append extend insert remove clear copy sort reverse add discard intersection union difference group groups groupdict span start end search match fullmatch findall finditer sub subn escape compile I S M IGNORECASE DOTALL MULTILINE Counter defaultdict deque product permutations combinations chain repeat islice reduce floor ceil sqrt fabs pi e'.split())
FROM_MEMBERS = {'re':set('search match fullmatch findall finditer sub subn split escape compile I S M IGNORECASE DOTALL MULTILINE'.split()),'math':set('floor ceil sqrt fabs pi e'.split()),'collections':{'Counter','defaultdict','deque'},'itertools':set('product permutations combinations chain repeat islice'.split()),'functools':{'reduce'},'statistics':{'mean','median'},'typing':set('Any List Dict Tuple Set Optional Union Iterable Sequence Mapping'.split())}
FORBIDDEN = {'open','input','eval','exec','compile','globals','locals','vars','getattr','setattr','delattr','dir','help','breakpoint','type','object','super','memoryview','classmethod','staticmethod','property','exit','quit'}
BUILTINS = 'str int float bool list dict set tuple len range enumerate zip reversed sorted min max sum any all abs round divmod map filter isinstance next iter Exception ValueError TypeError IndexError KeyError StopIteration ZeroDivisionError AssertionError'.split()


def inspect_code(code):
    if not isinstance(code,str) or not code.strip() or len(code.encode())>32768:
        raise ValueError('Missing or oversized code')
    tree=ast.parse(code)
    if not any(isinstance(n,ast.FunctionDef) and n.name=='solve' for n in tree.body):
        raise ValueError('No solve function')
    for node in ast.walk(tree):
        if isinstance(node,(ast.ClassDef,ast.With,ast.AsyncWith,ast.AsyncFunctionDef,ast.Global,ast.Nonlocal,ast.Delete)):
            raise ValueError('Unsupported statement: '+type(node).__name__)
        if isinstance(node,ast.Name) and (node.id in FORBIDDEN or '__' in node.id):
            raise ValueError('Unsupported name: '+node.id)
        if isinstance(node,(ast.FunctionDef,ast.arg)):
            name=node.name if isinstance(node,ast.FunctionDef) else node.arg
            if '__' in name:
                raise ValueError('Dunder identifier')
        if isinstance(node,ast.Attribute) and node.attr not in ATTRIBUTES:
            raise ValueError('Unsupported attribute: '+node.attr)
        if isinstance(node,ast.Import):
            if any(n.name not in MODULES or (n.asname in FORBIDDEN or (n.asname is not None and "__" in n.asname)) for n in node.names):
                raise ValueError('Unsupported import')
        if isinstance(node,ast.ImportFrom):
            if node.level or node.module not in MODULES or any(n.name not in FROM_MEMBERS[node.module] or (n.asname in FORBIDDEN or (n.asname is not None and "__" in n.asname)) for n in node.names):
                raise ValueError('Unsupported from-import')
    for node in tree.body:
        if not isinstance(node,(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.Assign,ast.AnnAssign)) and not (isinstance(node,ast.Expr) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str)):
            raise ValueError('Unsupported top-level statement')
    return tree


def interpreter():
    framework=Path(sys.base_prefix)/'Resources/Python.app/Contents/MacOS/Python'
    return str(framework.resolve()) if framework.is_file() else os.path.realpath(sys._base_executable)


def sandbox_profile():
    runtime=str(Path(sys.base_prefix).resolve())
    return '(version 1)(allow default)(deny network*)(deny file-write*)(deny file-read* (subpath "/Users"))(allow file-read* (subpath '+json.dumps(runtime)+'))(deny process-fork)'


WORKER = r'''
import builtins,json,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(1,2))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
sys.setrecursionlimit(200)
payload=json.loads(sys.stdin.read(65536))
allowed_modules=set(payload['modules'])
real_import=builtins.__import__
def guarded_import(name,globals=None,locals=None,fromlist=(),level=0):
    if level or name not in allowed_modules:raise ImportError('Module not allowed')
    return real_import(name,globals,locals,fromlist,0)
safe={name:getattr(builtins,name) for name in payload['builtins']}
safe['__import__']=guarded_import
namespace={'__builtins__':safe}
try:
    exec(compile(payload['code'],'<registered-explanation>','exec'),namespace,namespace)
    result=namespace['solve'](payload['input'])
    response={'status':'ok','output':str(result)[:4096]}
except BaseException as error:
    response={'status':'program_error','error_type':type(error).__name__}
sys.stdout.write(json.dumps(response))
'''


def run(code,text,memory_limit_kib=256*1024):
    if type(memory_limit_kib) is not int or not 16*1024 <= memory_limit_kib <= 256*1024:
        raise ValueError("Memory watchdog must be between16and256MiB")
    try:
        inspect_code(code)
    except (ValueError,SyntaxError) as error:
        return {'status':'unsupported_code','error':str(error)[:300]}
    if not isinstance(text,str) or len(text.encode())>16384:
        return {'status':'unsupported_input'}
    if sys.platform!='darwin' or not Path('/usr/bin/sandbox-exec').is_file():
        raise RuntimeError('Checked macOS execution sandbox required; no unsandboxed fallback')
    request={'code':code,'input':text,'modules':sorted(MODULES),'builtins':BUILTINS}
    command=['/usr/bin/sandbox-exec','-p',sandbox_profile(),interpreter(),'-P','-S','-B','-c',WORKER]
    child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={'PATH':'/usr/bin:/bin','LC_CTYPE':'UTF-8','PYTHONHASHSEED':'0'})
    started=time.monotonic()
    try:
        stdout,stderr=child.communicate(json.dumps(request),timeout=.05)
    except subprocess.TimeoutExpired:
        while True:
            if time.monotonic()-started>3:
                child.kill();child.communicate()
                return {'status':'timeout'}
            sample=subprocess.run(['/bin/ps','-o','rss=','-p',str(child.pid)],capture_output=True,text=True,timeout=1)
            if sample.returncode==0 and sample.stdout.strip() and int(sample.stdout)>memory_limit_kib:
                child.kill();child.communicate()
                return {'status':'memory_limit'}
            try:
                stdout,stderr=child.communicate(timeout=.05)
                break
            except subprocess.TimeoutExpired:
                continue
    if child.returncode:
        return {'status':'process_error','returncode':child.returncode}
    if len(stdout)>8192:
        return {'status':'invalid_worker_output'}
    try:
        response=json.loads(stdout)
    except json.JSONDecodeError:
        return {'status':'invalid_worker_output'}
    if response.get('status') not in {'ok','program_error'}:
        return {'status':'invalid_worker_output'}
    return response
