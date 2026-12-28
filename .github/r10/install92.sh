set -euo pipefail
export SOURCE_DATE_EPOCH=1700000000
mkdir "$RUNNER_TEMP/trial"
git archive d83660cebe5452b63c1b5c9386e5b76eafdde6d0 | tar xf - -C "$RUNNER_TEMP/trial"
cd "$RUNNER_TEMP/trial"
python -Werror -c 'from setuptools.build_meta import build_wheel;build_wheel("dist")'
echo "cbb9414df232fbb30dce93d400d84ad8cf507bfd25000cf4cba9468faffe773a  $(echo dist/*.whl)" | sha256sum -c -
python -m pip install --no-index dist/*.whl
python -m pip check
python -m pip list --format=freeze >"$RUNNER_TEMP/packages.txt"
cd "$RUNNER_TEMP"
python -I -Werror - <<'PY'
import os,sys,json,hashlib,platform,cryptography,continuity_cosign
from pathlib import Path
from importlib.metadata import requires
version=cryptography.__version__
assert version==os.environ['CRYPTO']
assert f"{sys.version_info.major}.{sys.version_info.minor}"==os.environ['PY_MINOR']
assert Path(continuity_cosign.__file__).is_relative_to(sys.prefix)
assert 'cryptography=='+version in requires('nous-lang')
import _version,importlib.metadata
assert _version.__version__==importlib.metadata.version("nous-lang")=="14.0.1"
assert _version.__version_tuple__==(14,0,1)
wheel=next(Path('trial/dist').glob('*.whl'))
data=dict(nous=_version.__version__,python=platform.python_version(),crypto=version,wheel=hashlib.sha256(wheel.read_bytes()).hexdigest())
Path('environment.json').write_text(json.dumps(data))
PY
nous --help | grep -F 'v14.0.1'
nous version | grep -F 'v14.0.1'
