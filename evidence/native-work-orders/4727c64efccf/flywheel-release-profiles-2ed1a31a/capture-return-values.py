"""Observe the synthetic agreements and certificate returned by the unmodified TEST producer."""
import json
import runpy
import sys
from pathlib import Path

output = Path(sys.argv[1]).resolve()
program = Path(sys.argv[2]).resolve()
output.mkdir(mode=0o700)
sys.argv = [str(program), *sys.argv[3:]]
sys.path.insert(0, str(program.parent))
orders = 0


def save(name, data):
    with (output / name).open('xb') as target:
        target.write(data)


def document(name, value):
    save(name, (json.dumps(value, indent=2, sort_keys=True) + '\n').encode())


def observe(frame, event, result):
    global orders
    if event != 'return' or result is None:
        return
    origin = frame.f_globals.get('__name__')
    name = frame.f_code.co_name
    if origin == 'sovereign_work' and name == 'create_job':
        orders += 1
        document(f'job-{orders}.json', result)
        save(f'order-{orders}.json', frame.f_locals['order_raw'])
    elif origin == 'sovereign_compute.frontier_capture' and name == 'certificate':
        document('origin-certificate.json', result)
    elif origin == '__main__' and name == 'construction' and Path(frame.f_code.co_filename) == program:
        document('asset-description.json', result[1])


sys.setprofile(observe)
try:
    runpy.run_path(str(program), run_name='__main__')
finally:
    sys.setprofile(None)
if orders != 2 or len(list(output.iterdir())) != 6:
    raise ValueError('The normal producer did not return all six intended synthetic witnesses')
