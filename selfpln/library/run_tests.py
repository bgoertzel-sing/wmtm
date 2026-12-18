#!/usr/bin/env python3
"""Run the tests of lib_selfpln.metta in PeTTa.

    python3 run_tests.py PETTA_ROOT

PETTA_ROOT is a checkout of trueagi-io/PeTTa, revision 76ae601.  PLN is fetched the first time.
"""
import os, re, shutil, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) != 2: sys.exit(__doc__)
root = os.path.abspath(sys.argv[1]); folder = os.path.join(root, 'repos', 'SelfPLN_tests'); os.makedirs(folder, exist_ok=True)
for f in ('lib_selfpln.metta', 'test_selfpln.metta'): shutil.copy(os.path.join(here, f), folder)
out = subprocess.run(['sh', 'run.sh', 'repos/SelfPLN_tests/test_selfpln.metta'], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     env=dict(os.environ, LANG='C.UTF-8')).stdout.decode('utf8', 'replace')
shutil.rmtree(folder); out = re.sub(r'\x1b\[[0-9;]*m', '', out)
with open(os.path.join(here, 'test_selfpln.metta')) as f: wanted = len(re.findall(r'^!\(test ', f.read(), re.M))
passed, failed = out.count('\u2705'), out.count('\u274c')
print(f'{passed} passed, {failed} failed' + ('' if passed + failed == wanted else f', {wanted - passed - failed} not run'))
if failed or passed != wanted:
    print('The end of the output was:\n' + out[-3000:]); sys.exit(1)
