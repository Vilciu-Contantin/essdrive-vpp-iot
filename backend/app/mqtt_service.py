import json, os
import paho.mqtt.client as mqtt

def publish_command(plant_id: str, device_id: str, command_id: str, payload: dict):
    host = os.getenv("MQTT_HOST", "localhost")
    port = int(os.getenv("MQTT_PORT", "1883"))
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    username, password = os.getenv("MQTT_USERNAME"), os.getenv("MQTT_PASSWORD")
    if username:
        client.username_pw_set(username, password)
    client.connect(host, port, 10)
    topic = f"essdrive/v1/demo/{plant_id}/{device_id}/commands"
    body = {"command_id": command_id, **payload}
    result = client.publish(topic, json.dumps(body), qos=1)
    result.wait_for_publish(timeout=5)
    client.disconnect()
    return topic
