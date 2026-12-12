"""Hardware detection used to recommend a model profile."""

from __future__ import annotations

import functools
import json
import platform
import shutil
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

import psutil


@dataclass
class GPUInfo:
    name: str
    vram_gb: float | None = None
    vendor: str = "unknown"


@dataclass
class HardwareInfo:
    os: str
    os_version: str
    cpu: str
    cpu_cores: int
    cpu_threads: int
    ram_gb: float
    ram_available_gb: float
    disk_free_gb: float
    gpus: list[GPUInfo] = field(default_factory=list)

    @property
    def best_vram_gb(self) -> float:
        dedicated = [g.vram_gb for g in self.gpus if g.vram_gb and g.vendor in ("nvidia", "amd-discrete")]
        return max(dedicated, default=0.0)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["best_vram_gb"] = self.best_vram_gb
        return d


def _run(cmd: list[str], timeout: float = 6.0) -> str:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)  # noqa: S603
        return out.stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def _nvidia_gpus() -> list[GPUInfo]:
    if not shutil.which("nvidia-smi"):
        return []
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"])
    gpus = []
    for line in out.strip().splitlines():
        try:
            name, mem = (x.strip() for x in line.split(","))
            gpus.append(GPUInfo(name=name, vram_gb=round(float(mem) / 1024, 1), vendor="nvidia"))
        except ValueError:
            continue
    return gpus


def _windows_gpus() -> list[GPUInfo]:
    out = _run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json",
        ]
    )
    try:
        data = json.loads(out) if out.strip() else []
    except json.JSONDecodeError:
        return []
    if isinstance(data, dict):
        data = [data]
    gpus = []
    for item in data:
        name = str(item.get("Name") or "Unknown GPU")
        lname = name.lower()
        vendor = "nvidia" if "nvidia" in lname else "intel" if "intel" in lname else "unknown"
        if "amd" in lname or "radeon" in lname:
            # "AMD Radeon(TM) Graphics" without a model number is an integrated APU.
            vendor = (
                "amd-discrete" if any(ch.isdigit() for ch in name.replace("(TM)", "")) else "amd-integrated"
            )
        # AdapterRAM is a 32-bit field and is capped at 4 GB; treat as a lower bound.
        ram = item.get("AdapterRAM")
        gpus.append(GPUInfo(name=name, vram_gb=round(ram / 1024**3, 1) if ram else None, vendor=vendor))
    return gpus


def _linux_gpus() -> list[GPUInfo]:
    out = _run(["lspci"])
    gpus = []
    for line in out.splitlines():
        if "VGA" in line or "3D controller" in line:
            name = line.split(":", 2)[-1].strip()
            lname = name.lower()
            vendor = "nvidia" if "nvidia" in lname else "intel" if "intel" in lname else "unknown"
            if "amd" in lname or "radeon" in lname:
                vendor = "amd-discrete"
            gpus.append(GPUInfo(name=name, vendor=vendor))
    return gpus


def _cpu_name() -> str:
    if sys.platform == "win32":
        out = _run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).Name"])
        if out.strip():
            return out.strip().splitlines()[0]
    elif Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text(errors="ignore").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "Unknown CPU"


@functools.lru_cache(maxsize=1)
def _static_info() -> tuple[str, tuple[GPUInfo, ...]]:
    """CPU name and GPUs need slow subprocess probes and never change while running: cache them."""
    gpus = _nvidia_gpus()
    if not gpus:
        gpus = _windows_gpus() if sys.platform == "win32" else _linux_gpus()
    return _cpu_name(), tuple(gpus)


def detect(data_dir: Path | None = None) -> HardwareInfo:
    vm = psutil.virtual_memory()
    disk_path = data_dir if data_dir and data_dir.exists() else Path.home()
    cpu, gpus = _static_info()
    return HardwareInfo(
        os=platform.system(),
        os_version=platform.version(),
        cpu=cpu,
        cpu_cores=psutil.cpu_count(logical=False) or 1,
        cpu_threads=psutil.cpu_count(logical=True) or 1,
        ram_gb=round(vm.total / 1024**3, 1),
        ram_available_gb=round(vm.available / 1024**3, 1),
        disk_free_gb=round(shutil.disk_usage(disk_path).free / 1024**3, 1),
        gpus=list(gpus),
    )
