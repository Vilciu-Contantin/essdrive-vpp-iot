def test_topic_contract():
    topic = "essdrive/v1/demo/plant-001/gateway-001/telemetry"
    parts = topic.split("/")
    assert parts[0:2] == ["essdrive", "v1"]
    assert parts[-1] == "telemetry"
