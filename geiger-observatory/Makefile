PY ?= python3

install:
	./packaging/install.sh
uninstall:
	./packaging/uninstall.sh
test:
	$(PY) -m pytest app/tests
clean:
	find . -name __pycache__ -prune -exec rm -rf {} +
	rm -rf app/build app/*.egg-info .pytest_cache
