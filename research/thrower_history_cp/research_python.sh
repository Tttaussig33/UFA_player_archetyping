#!/bin/zsh
# Keep the macOS OpenMP dependency inside the project's Python environment.
set -eu
research_root=${0:A:h:h:h}
research_python="$research_root/.venv/bin/python"
if [[ "$(uname -s)" == Darwin ]]; then
  research_omp_dir=$("$research_python" -c 'import importlib.util, pathlib; s=importlib.util.find_spec("sklearn"); print(pathlib.Path(s.origin).parent / ".dylibs" if s else "")')
  if [[ -f "$research_omp_dir/libomp.dylib" ]]; then
    export DYLD_LIBRARY_PATH="$research_omp_dir${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
  fi
fi
exec "$research_python" "$@"
