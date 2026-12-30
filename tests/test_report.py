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
