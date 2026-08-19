.PHONY: help install dev audit heal chaos cost tui serve clean

help:
	@echo "DevOps-God: The Autonomous Cloud-Native Platform Engine"
	@echo "Available commands:"
	@echo "  make install  - Install Python dependencies"
	@echo "  make audit    - Run DevSecOps security & policy audit"
	@echo "  make heal     - Run AI SRE self-healing incident remediation"
	@echo "  make chaos    - Trigger Chaos Engineering resilience test"
	@echo "  make cost     - Run FinOps predictive cost estimator"
	@echo "  make tui      - Launch interactive Terminal UI"
	@echo "  make serve    - Launch Web Control Plane Dashboard (http://localhost:8000)"

install:
	python -m pip install -r requirements.txt

audit:
	python -m cli.main audit

heal:
	python -m cli.main heal

chaos:
	python -m cli.main chaos

cost:
	python -m cli.main cost

tui:
	python -m cli.main tui

serve:
	python -m cli.main serve
