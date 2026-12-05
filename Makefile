.PHONY: run test docker-run quick

run: docker-run

docker-run:
	docker build -t quoteshield .
	docker run --rm quoteshield

test:
	python -m pytest -q

quick:
	python -m src.main --quick