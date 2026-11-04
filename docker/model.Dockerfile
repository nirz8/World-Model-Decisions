FROM nvidia/cuda:12.8.1-cudnn-devel-ubuntu24.04
COPY --from=ghcr.io/astral-sh/uv:0.8.12 /uv /uvx /usr/local/bin/
ENV DEBIAN_FRONTEND=noninteractive UV_LINK_MODE=copy PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake git curl ffmpeg libgl1 libegl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/cosmos-policy
COPY external/cosmos-policy/ /opt/cosmos-policy/
COPY patches/ /opt/wmd-patches/
RUN git apply --check /opt/wmd-patches/0001-defer-unused-training-checkpoints.patch && git apply /opt/wmd-patches/0001-defer-unused-training-checkpoints.patch
ENV UV_PYTHON_INSTALL_DIR=/opt/python
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --extra cu128 --group robocasa --no-dev --python 3.10.18
RUN uv pip freeze > /opt/python-freeze.txt
RUN git apply --check /opt/wmd-patches/0005-defer-simulator-imports.patch && git apply /opt/wmd-patches/0005-defer-simulator-imports.patch
COPY external/robocasa-cosmos-policy/ /opt/robocasa/
COPY external/robosuite/ /opt/robosuite/
COPY src/ /workspace/src/
COPY configs/ /workspace/configs/
ENV PATH=/opt/cosmos-policy/.venv/bin:$PATH \
    PYTHONPATH=/workspace/src:/opt/robocasa:/opt/robosuite:/opt/cosmos-policy \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled DETERMINISTIC=true \
    HF_HOME=/tmp/hf MUJOCO_GL=egl PYOPENGL_PLATFORM=egl NUMBA_CACHE_DIR=/tmp/numba
CMD ["python", "-m", "wmd.cli", "gpu-probe"]
