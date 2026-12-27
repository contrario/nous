set -euo pipefail
export SOURCE_DATE_EPOCH=1700000000
mkdir "$RUNNER_TEMP/trial"
git archive f9e518e9c1a9f9f3f4f3e0a3de569479272df843 | tar xf - -C "$RUNNER_TEMP/trial"
cd "$RUNNER_TEMP/trial"
python -Werror -c 'from setuptools.build_meta import build_wheel;build_wheel("dist")'
echo "019ec10d37cc93de3001209fdb57dde0b22473fa84925f9285ee3ca603b11e91  $(echo dist/*.whl)" | sha256sum -c -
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
wheel=next(Path('trial/dist').glob('*.whl'))
data=dict(python=platform.python_version(),crypto=version,wheel=hashlib.sha256(wheel.read_bytes()).hexdigest())
Path('environment.json').write_text(json.dumps(data))
PY
nous --help >/dev/null
