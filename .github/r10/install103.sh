set -euo pipefail
export SOURCE_DATE_EPOCH=1700000000
mkdir "$RUNNER_TEMP/trial"
git archive fee47fedd2ec3dcc53b030cfc08719830735b7a9 | tar xf - -C "$RUNNER_TEMP/trial"
cd "$RUNNER_TEMP/trial"
python -Werror -c 'from setuptools.build_meta import build_wheel;build_wheel("dist")'
echo "41568441845fe17ae96c2c064b9d0798fee1a990b03a5ec3ac2117f6a70a7694  $(echo dist/*.whl)" | sha256sum -c -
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
assert _version.__version__==importlib.metadata.version("nous-lang")=="15.0.0"
assert _version.__version_tuple__==(15,0,0)
wheel=next(Path('trial/dist').glob('*.whl'))
data=dict(nous=_version.__version__,python=platform.python_version(),crypto=version,wheel=hashlib.sha256(wheel.read_bytes()).hexdigest())
Path('environment.json').write_text(json.dumps(data))
PY
nous --help | grep -F 'v15.0.0'
nous version | grep -F 'v15.0.0'
