"""JSON-only runtime, no file/network/process access after imports.

The whitelist interpreter is the primary boundary, audit hook is defense in depth,
not an OS sandbox for arbitrary Python or native extensions.
"""
import json
import sys
from runtime import execute

def deny_io(event, args):
    if event == 'open' or event.startswith(('socket.', 'subprocess.', 'os.system', 'os.spawn', 'ctypes.')):
        raise PermissionError('Runtime I/O prohibited')

if __name__ == '__main__':
    sys.addaudithook(deny_io)
    try:
        request = json.loads(sys.stdin.read(65537))
        if set(request) != {'state', 'program'}: raise ValueError('Unexpected request fields')
        print(json.dumps({'status': 'ok', 'values': execute(**request)}, ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'status': 'error', 'type': type(exc).__name__}, ensure_ascii=False))
        sys.exit(1)
