# Runtime Intelligence

[![Tests](https://github.com/salimsdn/Runtime-Intelligence-/actions/workflows/tests.yml/badge.svg)](https://github.com/salimsdn/Runtime-Intelligence-/actions/workflows/tests.yml)

A lightweight, local-first runtime monitor for Godot 4 projects. A small Python service records host telemetry while an optional GDScript autoload samples engine metrics. Inspect live snapshots, mark scenario boundaries, and export a Markdown report without sending data off your machine.

> This is an early-stage monitoring tool, not a certified benchmark suite. If it helps your project, consider giving it a star or contributing a test, bug report, or improvement.

## What it measures

- **Host:** CPU utilization and frequency, memory and swap use, disk throughput, and optional NVIDIA GPU utilization, memory, temperature, and graphics clock.
- **Godot:** FPS, approximate frame time, process and physics-process time, object and node counts, static memory, and selected physics/rendering monitors.
- **Scenarios:** timestamped events let you label the start and end of a test run in reports.
- **Reports:** JSON endpoints for integrations plus a readable Markdown summary.

Monitoring is best-effort: sensor availability depends on the operating system, drivers, hardware, and Godot version. Interpret utilization carefully; a high or low reading alone does not identify a bottleneck.

## How it works

![Runtime Intelligence architecture: the optional Godot bridge and local Python host sampler send timestamped records to the local store, which serves snapshots and reports.](docs/images/architecture.svg)

The Python service samples host metrics on its own. Add the optional Godot autoload to include engine metrics and scenario events in the same local history. The service stores records locally and exposes them through its HTTP API.

## Reading a run

![Illustrative CPU and FPS time series with scenario markers, showing how recorded events can provide context when reviewing metrics. The values are examples, not benchmark results.](docs/images/run-timeline.svg)

This example is illustrative, not measured project data. Mark scenario boundaries with events, then compare the surrounding samples in a report. Correlated changes can help focus an investigation, but are not proof of a bottleneck.

## Quick start

**Requirements:** Python 3.10 or newer, Windows 10/11 (the first supported target), and Godot 4.5.1 or newer for engine metrics. Python host sampling can be tried on other platforms, but they are not yet validated.

1. Clone this repository and open a terminal in its directory.
2. Install the Python dependency and start the local service:

   ```powershell
   py -m pip install -r requirements.txt
   py -m runtime_intelligence.server --interval 1
   ```

   The service listens on `http://127.0.0.1:8765`. Leave this terminal open.
3. In a second terminal, check that it is running:

   ```powershell
   Invoke-RestMethod http://127.0.0.1:8765/health
   ```

4. In Godot, copy `godot/runtime_intelligence.gd` into your project, then add it under **Project > Project Settings > Autoload** with the name `RuntimeIntelligence`.
5. Run your project and inspect `http://127.0.0.1:8765/snapshot`. Stop the service with `Ctrl+C`.

Without the Godot autoload, the service still collects host samples and produces a host-only report.

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Check service availability |
| `GET` | `/snapshot` | Latest host and Godot samples |
| `GET` | `/history?seconds=60` | Recent samples (up to 24 hours) |
| `GET` | `/report` | Summary as JSON |
| `GET` | `/report.md` | Summary as Markdown |
| `POST` | `/event` | Record a named event |

Example event request:

```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8765/event `
  -ContentType 'application/json' `
  -Body '{"name":"simulation_started","details":{"scenario":"500_npcs"}}'
```

In a Godot test controller, the autoload offers the same marker:

```gdscript
RuntimeIntelligence.mark_event("simulation_started", {"scenario": "500_npcs"})
RuntimeIntelligence.mark_event("simulation_finished", {"scenario": "500_npcs"})
```

Samples are appended to `data/samples.jsonl`; session metadata is written to `data/session.json`. These local runtime files are git-ignored.

## Optional NVIDIA telemetry

Install current NVIDIA drivers and make sure `nvidia-smi` is available on `PATH`. Disable NVIDIA sampling with `--no-nvidia`. AMD and Intel GPU telemetry, CPU/GPU temperatures on other hardware, and per-process GPU utilization are not implemented.

## Safety and interpretation

- The HTTP service binds to loopback (`127.0.0.1`) only; it is not intended to be exposed to a network.
- The tool reads telemetry and writes local samples. It does not execute shell commands, access remote URLs, upload telemetry, or edit your game project.
- Sensor reads are best-effort and may be unavailable. Missing readings are not zero.
- Sampling has overhead. Compare against an unmonitored baseline and begin with a 1-second interval.
- For repeatable comparisons, keep resolution, renderer, scene, game settings, power mode, background workload, warm-up, and run duration consistent.

## Contributing

Bug reports, reproducible examples, tests, and focused improvements are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup and project boundaries. Please avoid including private gameplay data or machine-specific telemetry in issues.

## Current limitations

- GPU telemetry currently supports NVIDIA only.
- The Godot bridge reports engine-level monitors, not the execution time of every script.
- There is no warm-up or benchmark orchestration; controlled scenarios are the user's responsibility.
- Sensor and monitor availability varies by platform, hardware, drivers, and Godot version.

## License

MIT. See [LICENSE](LICENSE).
