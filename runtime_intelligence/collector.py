from __future__ import annotations
import shutil
import subprocess
import time
from typing import Any
import psutil

class HostCollector:
    def __init__(self, enable_nvidia_smi: bool = True):
        self.enable_nvidia_smi = enable_nvidia_smi and shutil.which("nvidia-smi") is not None
        self._last_disk = psutil.disk_io_counters()
        self._last_disk_time = time.monotonic()
        # Prime CPU counters; first cpu_percent() value is otherwise not meaningful.
        psutil.cpu_percent(interval=None, percpu=True)

    def sample(self) -> dict[str, Any]:
        now = time.time()
        cpu_per_core = psutil.cpu_percent(interval=None, percpu=True)
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        disk_now = psutil.disk_io_counters()
        mono = time.monotonic()
        elapsed = max(mono - self._last_disk_time, 0.001)
        disk_rate = None
        if disk_now and self._last_disk:
            disk_rate = {
                "read_bytes_per_sec": max(0, disk_now.read_bytes - self._last_disk.read_bytes) / elapsed,
                "write_bytes_per_sec": max(0, disk_now.write_bytes - self._last_disk.write_bytes) / elapsed,
            }
        self._last_disk, self._last_disk_time = disk_now, mono

        result = {
            "type": "host",
            "timestamp": now,
            "cpu": {
                "total_percent": psutil.cpu_percent(interval=None),
                "per_core_percent": cpu_per_core,
                "logical_cores": psutil.cpu_count(logical=True),
                "physical_cores": psutil.cpu_count(logical=False),
                "frequency_mhz": (
                    {"current": psutil.cpu_freq().current,
                     "min": psutil.cpu_freq().min,
                     "max": psutil.cpu_freq().max}
                    if psutil.cpu_freq() else None
                ),
            },
            "memory": {
                "total_bytes": vm.total, "available_bytes": vm.available,
                "used_bytes": vm.used, "percent": vm.percent,
                "swap_total_bytes": swap.total, "swap_used_bytes": swap.used,
                "swap_percent": swap.percent,
            },
            "disk": disk_rate,
            "nvidia_gpu": self._nvidia_sample() if self.enable_nvidia_smi else None,
        }
        return result

    @staticmethod
    def _nvidia_sample():
        query = "utilization.gpu,utilization.memory,memory.total,memory.used,temperature.gpu,clocks.gr"
        try:
            completed = subprocess.run(
                ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=1.5, check=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            rows = []
            for line in completed.stdout.strip().splitlines():
                values = [v.strip() for v in line.split(",")]
                if len(values) != 6:
                    continue
                def number(v):
                    try: return float(v)
                    except ValueError: return None
                rows.append({
                    "utilization_percent": number(values[0]),
                    "memory_utilization_percent": number(values[1]),
                    "memory_total_mib": number(values[2]),
                    "memory_used_mib": number(values[3]),
                    "temperature_c": number(values[4]),
                    "graphics_clock_mhz": number(values[5]),
                })
            return rows or None
        except (subprocess.SubprocessError, OSError):
            return None
