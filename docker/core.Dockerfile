FROM python:3.10.18-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/workspace/src
WORKDIR /workspace
COPY src/ /workspace/src/
COPY tests/ /workspace/tests/
COPY configs/ /workspace/configs/
COPY diagnostics/candidate_contract/ /workspace/diagnostics/candidate_contract/
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]
