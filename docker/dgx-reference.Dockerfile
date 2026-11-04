FROM pytorch/pytorch@sha256:27c3135420bc184e86977170b6158c6133be3c7cc5c35e9e4fa87bdda629dc2b
LABEL org.opencontainers.image.title="WMD explicit Volta reference inference"
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY docker/dgx-model.requirements.txt docker/dgx-model.constraints.txt docker/dgx-transitive.constraints.txt /requirements/
RUN python -m venv --system-site-packages /opt/wmd-python && /opt/wmd-python/bin/pip install --no-cache-dir -c /requirements/dgx-model.constraints.txt -c /requirements/dgx-transitive.constraints.txt -r /requirements/dgx-model.requirements.txt && /opt/wmd-python/bin/pip install --no-cache-dir --no-deps megatron-core==0.14.0
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY external/cosmos-policy/ /opt/cosmos-policy/
COPY patches/ /opt/wmd-patches/
WORKDIR /opt/cosmos-policy
RUN python - <<'PY'
import hashlib,json,subprocess
from pathlib import Path
names=['0001-defer-unused-training-checkpoints.patch','0002-dgx-torch-reference.patch','0005-defer-simulator-imports.patch','0006-defer-unused-reason-model.patch']
patches=[]
for name in names:
 p=Path('/opt/wmd-patches')/name
 subprocess.run(['git','apply','--check',str(p)],check=True);subprocess.run(['git','apply',str(p)],check=True)
 patches.append({'name':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
Path('wmd-patches.json').write_text(json.dumps({'source_commit':'18a2accadf4e7a3531e56754102af5a24d2316da','patches':patches,'scope':'explicit reference source; numerical/native parity unqualified'}))
PY
COPY src/ /workspace/src/
COPY configs/ /workspace/configs/
COPY diagnostics/dgx_limits_2026-11-04/import_reference.py /workspace/import_reference.py
ENV PATH=/opt/wmd-python/bin:$PATH PYTHONPATH=/workspace/src:/opt/cosmos-policy \
    HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 WANDB_MODE=disabled \
    HF_HOME=/tmp/hf MPLCONFIGDIR=/tmp/mpl WMD_REFERENCE_DTYPE=bfloat16 OMP_NUM_THREADS=2
RUN python -c "import subprocess; r=subprocess.run(['python','-m','pip','check'],capture_output=True,text=True); assert not r.stderr and (r.returncode==0 or r.stdout.strip()=='megatron-core 0.14.0 has requirement numpy<2.0.0, but you have numpy 2.2.6.'),r.stdout+r.stderr" && python -m pip freeze > /opt/python-freeze.txt
WORKDIR /workspace
CMD ["python", "/workspace/import_reference.py"]
