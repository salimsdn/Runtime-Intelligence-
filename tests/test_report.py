from runtime_intelligence.report import build_report

def test_empty_report():
    report = build_report([])
    assert report["record_count"] == 0
    assert report["host"]["cpu_total_percent"] is None

def test_report_stats():
    records = [
        {"type": "host", "timestamp": 1, "cpu": {"total_percent": 20},
         "memory": {"percent": 40, "used_bytes": 1024**3}},
        {"type": "host", "timestamp": 2, "cpu": {"total_percent": 60},
         "memory": {"percent": 80, "used_bytes": 2*1024**3}},
        {"type": "godot", "timestamp": 2, "fps": 50, "frame_time_ms": 20, "monitors": {}},
    ]
    report = build_report(records)
    assert report["host"]["cpu_total_percent"]["mean"] == 40
    assert report["godot"]["fps"]["min"] == 50

def test_report_ignores_missing_and_nonfinite_values():
    records = [
        {"type": "host", "cpu": {"total_percent": float("nan")},
         "memory": {"percent": True, "used_bytes": "unknown"}},
        {"type": "host", "cpu": {"total_percent": 25},
         "memory": {"percent": 50, "used_bytes": 1024**3}},
    ]
    report = build_report(records)
    assert report["host"]["cpu_total_percent"] == {
        "min": 25.0,
        "mean": 25.0,
        "max": 25.0,
        "samples": 1,
    }

def test_markdown_report_has_empty_events_section():
    from runtime_intelligence.report import markdown_report

    report = build_report([])
    markdown = markdown_report(report)
    assert "- None recorded" in markdown
