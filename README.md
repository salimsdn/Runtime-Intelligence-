# Runtime Intelligence (prototype)

A lightweight, local-first monitor for Godot 4.x projects. Python samples host telemetry;
a small GDScript autoload reports Godot runtime metrics. Samples are stored as JSONL and
can be summarized into a Markdown report.

## Scope and safety

- Read-only with respect to the host and the game project.
- Binds the HTTP service to `127.0.0.1` only.
- No shell execution, remote access, telemetry upload, or automatic code editing.
- Monitoring is best-effort. Sensor availability depends on Windows, drivers and hardware.
- Monitoring itself consumes resources; use a 1-second interval initially and compare
  against an unmonitored baseline.

This is a monitoring foundation, not a certified benchmark suite. Avoid comparing runs
unless resolution, renderer, scene, game settings, power mode, background workload and
test duration are controlled.

## Requirements

- Windows 10/11 (first target); Python 3.10+
- `psutil`
- Godot 4.5.1 or later (GDScript bridge is deliberately simple)

Install Python dependency:

```powershell
py -m pip install -r requirements.txt
```

Optional GPU telemetry:
- NVIDIA: install current NVIDIA drivers and ensure `nvidia-smi` is available on PATH.
- AMD/Intel: GPU utilization/temperature are not yet implemented by this prototype.
- CPU/GPU temperature and clocks are not reliably exposed by standard Windows APIs.
  For those, use LibreHardwareMonitor separately; this prototype does not scrape its UI
  or require elevated privileges.

## Start

From this directory:

```powershell
py -m runtime_intelligence.server --interval 1
```

The service listens on `http://127.0.0.1:8765`. Check:

- `GET /health`
- `GET /snapshot`
- `GET /history?seconds=60`
- `GET /report`

The server writes data to `data/samples.jsonl` and metadata to `data/session.json`.

## Connect Godot

1. Copy `godot/runtime_intelligence.gd` into your project, e.g. `res://addons/runtime_intelligence/runtime_intelligence.gd`.
2. In Project > Project Settings > Autoload, add it as `RuntimeIntelligence`.
3. Run the game. It posts a small runtime sample to the local Python service once per second.
4. Disable the autoload to stop Godot-side sampling.

The script uses Godot's `Performance` monitors where available. Some monitors may return
zero or be unavailable on a particular Godot version/platform; zero should not be
interpreted as proof of zero work.

## Mark simulation boundaries

Optional: from a test controller, call:

```gdscript
RuntimeIntelligence.mark_event("simulation_started", {"scenario": "500_npcs"})
RuntimeIntelligence.mark_event("simulation_finished", {"scenario": "500_npcs"})
```

Events are recorded with timestamps so reports can distinguish a simulation window.

## Claude / MCP integration

This prototype exposes a stable localhost HTTP API, not a new MCP server. Your existing
MCP server can later add read-only tools that call:

- `GET /snapshot`
- `GET /history?seconds=120`
- `GET /report`
- `POST /event` with `{"name":"simulation_started","details":{"scenario":"..."}}`

Do not add arbitrary URL fetching or shell execution to MCP. Keep the allowlist fixed.
If your current MCP server cannot be modified, a separate small MCP adapter can be added
later once its implementation and transport are known.

## Data format

Each JSONL row is a timestamped record with `type`:
- `host`: CPU, RAM, disk and optional NVIDIA telemetry
- `godot`: FPS, frame time and selected engine monitors
- `event`: named simulation markers

The report includes observed min/mean/max and sample counts. It does not claim a bottleneck
from utilization alone. Interpretations are deliberately cautious.

## Limitations / next steps

- No GPU vendor-neutral telemetry yet.
- No CPU/GPU temperature unless a supported sensor source is added.
- No per-process GPU utilization in this first version.
- The Godot bridge measures engine-level metrics, not every script's own execution time.
- Add controlled benchmark scenarios and a warm-up period before treating results as
  comparable.
