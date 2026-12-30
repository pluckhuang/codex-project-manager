#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export TEST_SKILL="${TEST_SKILL:-$PWD/project-manager}"
python3 -B -m unittest discover -s tests -p 'test_*.py'
node --test tests/test_roles.mjs
python3 -B "$TEST_SKILL/scripts/defect.py" examples/verified.json --require-complete
node examples/inventory/tests/stock.test.mjs
node examples/reload.mjs
