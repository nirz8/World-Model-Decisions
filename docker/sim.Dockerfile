FROM python:3.10.18-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MUJOCO_GL=egl PYOPENGL_PLATFORM=egl \
    NVIDIA_DRIVER_CAPABILITIES=graphics,utility,compute \
    PYTHONPATH=/workspace/src:/opt/robosuite:/opt/robocasa \
    NUMBA_CACHE_DIR=/tmp/numba MPLCONFIGDIR=/tmp/matplotlib
RUN apt-get update && apt-get install -y --no-install-recommends libegl1 libgl1 libglib2.0-0 gcc libc6-dev libevdev-dev && rm -rf /var/lib/apt/lists/*
COPY docker/sim.requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt && pip freeze > /opt/python-freeze.txt
# Explicit source imports avoid RoboCasa's stale numpy1.23/numba0.56 setup pins.
# No hidden editable install or upstream dependency mutation.
COPY external/robosuite/ /opt/robosuite/
COPY external/robocasa-cosmos-policy/ /opt/robocasa/
COPY src/ /workspace/src/
COPY configs/sources.lock.json /opt/wmd-sources.lock.json
WORKDIR /workspace
CMD ["python", "-m", "wmd.cli", "sim-import-probe"]
