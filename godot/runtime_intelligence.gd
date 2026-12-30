extends Node
## Runtime Intelligence bridge for Godot 4.5+.
## Add as an Autoload named RuntimeIntelligence.
## Sends read-only engine metrics to the local Python monitor.

@export var service_url: String = "http://127.0.0.1:8765"
@export_range(0.5, 10.0, 0.5) var sample_interval: float = 1.0
@export var enabled: bool = true

var _http: HTTPRequest
var _elapsed := 0.0
var _pending := false

func _ready() -> void:
    _http = HTTPRequest.new()
    _http.timeout = 1.0
    add_child(_http)
    set_process(enabled)

func _process(delta: float) -> void:
    if not enabled or _pending:
        return
    _elapsed += delta
    if _elapsed < sample_interval:
        return
    _elapsed = 0.0
    _send_sample()

func _send_sample() -> void:
    var fps := Engine.get_frames_per_second()
    var frame_ms := 1000.0 / maxf(float(fps), 0.001)
    var payload := {
        "type": "godot",
        "timestamp": Time.get_unix_time_from_system(),
        "fps": fps,
        "frame_time_ms": frame_ms,
        "process_frames": Engine.get_process_frames(),
        "monitors": {
            "object_count": Performance.get_monitor(Performance.OBJECT_COUNT),
            "resource_count": Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT),
            "node_count": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
            "orphan_node_count": Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT),
            "static_memory_bytes": Performance.get_monitor(Performance.MEMORY_STATIC),
            "static_memory_max_bytes": Performance.get_monitor(Performance.MEMORY_STATIC_MAX),
            "physics_2d_active_objects": Performance.get_monitor(Performance.PHYSICS_2D_ACTIVE_OBJECTS),
            "physics_2d_collision_pairs": Performance.get_monitor(Performance.PHYSICS_2D_COLLISION_PAIRS),
            "physics_2d_islands": Performance.get_monitor(Performance.PHYSICS_2D_ISLANDS),
            "physics_3d_active_objects": Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS),
            "render_objects_in_frame": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
            "render_primitives_in_frame": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
            "render_draw_calls_in_frame": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
        }
    }
    payload["monitors"]["process_time_ms"] = Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0
    payload["monitors"]["physics_process_time_ms"] = Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0
    var headers := PackedStringArray(["Content-Type: application/json"])
    _http.request_completed.connect(_on_request_completed, CONNECT_ONE_SHOT)
    var err := _http.request(service_url + "/godot_sample", headers, HTTPClient.METHOD_POST, JSON.stringify(payload))
    if err == OK:
        _pending = true
    else:
        _http.request_completed.disconnect(_on_request_completed)

func _on_request_completed(_result: int, _response_code: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
    _pending = false

func mark_event(event_name: String, details: Dictionary = {}) -> void:
    if not enabled:
        return
    var req := HTTPRequest.new()
    req.timeout = 1.0
    add_child(req)
    req.request_completed.connect(func(_r, _c, _h, _b): req.queue_free(), CONNECT_ONE_SHOT)
    req.request(service_url + "/event",
        PackedStringArray(["Content-Type: application/json"]),
        HTTPClient.METHOD_POST,
        JSON.stringify({"name": event_name, "details": details}))

func set_monitoring_enabled(value: bool) -> void:
    enabled = value
    set_process(enabled)
