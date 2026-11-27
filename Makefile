# Comandos locales. Requiere uv (https://docs.astral.sh/uv/) o un entorno virtual con pip.
PY := .venv/bin/python

install:            ## crea .venv e instala las dependencias
	uv venv --python 3.12 .venv
	uv pip install --python $(PY) -e ".[dev]"

run:                ## estimación y pronóstico de los mercados activos
	.venv/bin/stockcast run --market all

app:                ## panel en http://localhost:8501
	.venv/bin/stockcast app

test:
	$(PY) -m pytest -q

schedule:           ## instala el temporizador diario de systemd (usuario)
	mkdir -p ~/.config/systemd/user
	cp scripts/stockcast.timer ~/.config/systemd/user/
	sed "s|__REPO__|$(CURDIR)|" scripts/stockcast.service > ~/.config/systemd/user/stockcast.service
	systemctl --user daemon-reload && systemctl --user enable --now stockcast.timer
	systemctl --user list-timers stockcast.timer

.PHONY: install run app test schedule
