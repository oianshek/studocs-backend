# Autotests are not written yet: these targets are placeholders for them.
# Run the project from ../studocs-infra.
ifdef with-coverage
COV_FLAGS = --cov=app --cov-report=term-missing
endif

test-unit:
	pytest tests/unit -m unit $(COV_FLAGS)

test-integration:
	pytest tests/integration -m integration $(COV_FLAGS)

test:
	pytest tests/unit tests/integration -m "unit or integration" $(COV_FLAGS)
