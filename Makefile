# 一键入口。请先激活虚拟环境:source .venv/bin/activate
.PHONY: setup check demo

setup: ; pip install -r requirements.txt ruff pytest pre-commit && pre-commit install && pre-commit install --hook-type pre-push

check: ; pre-commit run --all-files && pytest -q && python scripts/probe.py --check

demo:  ; bash demo/run_demo.sh
