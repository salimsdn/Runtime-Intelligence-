# Contributing

Thanks for helping improve Runtime Intelligence. Small, focused changes are easiest to review.

## Set up locally

Use Python 3.10 or newer. From the repository root:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt pytest
py -m pytest -q
```

On macOS or Linux, activate the environment with `source .venv/bin/activate` and use `python` instead of `py`.

## Before opening an issue or pull request

- For a bug, include the operating system, Python version, Godot version (if relevant), steps to reproduce, and a sanitized error message.
- For a feature, describe the use case and how it should behave when a sensor or Godot monitor is unavailable.
- Keep changes focused and add tests for changed Python behavior.
- Run `python -m pytest -q` before submitting.

## Project boundaries

Runtime Intelligence is intended to stay local-first and read-only with respect to the host and monitored project. Contributions should not add telemetry uploads, arbitrary remote access, shell execution, automatic project edits, or a service binding beyond loopback without an explicit security and design discussion.

Hardware sensors are not consistently available. Represent unavailable readings explicitly rather than reporting them as zero, and avoid inferring performance bottlenecks from utilization alone.

## Pull requests

Explain the problem being solved, summarize the change, and include test results. If the change affects user setup or supported behavior, update the README as part of the same pull request.
