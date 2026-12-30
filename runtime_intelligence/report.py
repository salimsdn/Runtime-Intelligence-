from __future__ import annotations
from datetime import datetime, timezone
import math
from typing import Any

def _stats(values):
    values = [
        float(v)
        for v in values
        if isinstance(v, (int, float))
        and not isinstance(v, bool)
        and math.isfinite(float(v))
    ]
    if not values: return None
    return {"min": round(min(values), 3), "mean": round(sum(values)/len(values), 3),
            "max": round(max(values), 3), "samples": len(values)}

def _gib(used_bytes):
    if isinstance(used_bytes, bool) or not isinstance(used_bytes, (int, float)):
        return None
    return used_bytes / 1024**3

def build_report(records: list[dict[str, Any]]) -> dict[str, Any]:
    hosts = [r for r in records if r.get("type") == "host"]
    games = [r for r in records if r.get("type") == "godot"]
    events = [r for r in records if r.get("type") == "event"]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "host_samples": len(hosts),
        "godot_samples": len(games),
        "events": events,
        "host": {
            "cpu_total_percent": _stats([r.get("cpu", {}).get("total_percent") for r in hosts]),
            "ram_percent": _stats([r.get("memory", {}).get("percent") for r in hosts]),
            "ram_used_gib": _stats([_gib(r.get("memory", {}).get("used_bytes")) for r in hosts]),
            "nvidia_gpu_percent": _stats([
                (r.get("nvidia_gpu") or [{}])[0].get("utilization_percent") for r in hosts
            ]),
            "nvidia_temperature_c": _stats([
                (r.get("nvidia_gpu") or [{}])[0].get("temperature_c") for r in hosts
            ]),
        },
        "godot": {
            "fps": _stats([r.get("fps") for r in games]),
            "frame_time_ms": _stats([r.get("frame_time_ms") for r in games]),
            "process_time_ms": _stats([r.get("monitors", {}).get("process_time_ms") for r in games]),
            "physics_process_time_ms": _stats([r.get("monitors", {}).get("physics_process_time_ms") for r in games]),
            "object_count": _stats([r.get("monitors", {}).get("object_count") for r in games]),
            "node_count": _stats([r.get("monitors", {}).get("node_count") for r in games]),
            "orphan_node_count": _stats([r.get("monitors", {}).get("orphan_node_count") for r in games]),
            "static_memory_bytes": _stats([r.get("monitors", {}).get("static_memory_bytes") for r in games]),
        },
        "caveats": [
            "Utilization alone does not prove a bottleneck.",
            "Compare runs only under controlled, repeatable conditions.",
            "Unavailable sensor readings are omitted, not treated as zero.",
            "Godot monitor availability varies by engine version and platform."
        ]
    }

def markdown_report(report: dict[str, Any]) -> str:
    def fmt(v):
        if v is None: return "Unavailable"
        return f"min {v['min']} | mean {v['mean']} | max {v['max']} (n={v['samples']})"
    lines = [
        "# Runtime Intelligence report", "",
        f"Generated: {report['generated_at']}", "",
        f"Records: {report['record_count']} (host: {report['host_samples']}, Godot: {report['godot_samples']})",
        "", "## Host",
        f"- CPU utilization (%): {fmt(report['host']['cpu_total_percent'])}",
        f"- RAM utilization (%): {fmt(report['host']['ram_percent'])}",
        f"- RAM used (GiB): {fmt(report['host']['ram_used_gib'])}",
        f"- NVIDIA GPU utilization (%): {fmt(report['host']['nvidia_gpu_percent'])}",
        f"- NVIDIA GPU temperature (°C): {fmt(report['host']['nvidia_temperature_c'])}",
        "", "## Godot",
        f"- FPS: {fmt(report['godot']['fps'])}",
        f"- Approx. frame time from FPS (ms): {fmt(report['godot']['frame_time_ms'])}",
        f"- Engine process time (ms): {fmt(report['godot']['process_time_ms'])}",
        f"- Engine physics process time (ms): {fmt(report['godot']['physics_process_time_ms'])}",
        f"- Object count: {fmt(report['godot']['object_count'])}",
        f"- Node count: {fmt(report['godot']['node_count'])}",
        f"- Orphan nodes: {fmt(report['godot']['orphan_node_count'])}",
        f"- Static memory (bytes): {fmt(report['godot']['static_memory_bytes'])}",
        "", "## Events"
    ]
    event_lines = [
        f"- {e.get('name')} at {e.get('timestamp')}: {e.get('details', {})}"
        for e in report["events"]
    ]
    lines += event_lines if event_lines else ["- None recorded"]
    lines += ["", "## Interpretation cautions"] + [f"- {c}" for c in report["caveats"]]
    return "\n".join(lines) + "\n"
