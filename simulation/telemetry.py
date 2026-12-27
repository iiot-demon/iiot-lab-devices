"""Small MQTT publisher; no broker or cloud analytics implemented here."""
import datetime
import logging
import os
import ssl
import uuid
import json
import paho.mqtt.client as mqtt
from transport_tls import mqtt_tls, required_path

LOG = logging.getLogger(__name__)


class Publisher:
    def __init__(self, device_id, category):
        self.device_id = device_id
        self.category = category
        self.boot_id = str(uuid.uuid4())
        self.sequence = 0
        self.previous = None
        self.topic = f"factory/ot/{category}/{device_id}"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=device_id)
        self.client.max_queued_messages_set(8)
        user = os.getenv("MQTT_USERNAME")
        if user:
            self.client.username_pw_set(user, os.getenv("MQTT_PASSWORD"))
        if required_path("MQTT_TLS_DIR"):
            mqtt_tls(self.client)
        elif os.getenv("MQTT_TLS", "0") == "1":
            self.client.tls_set(ca_certs=os.getenv("MQTT_CA_FILE"),
                                certfile=os.getenv("MQTT_CERT_FILE"),
                                keyfile=os.getenv("MQTT_KEY_FILE"),
                                cert_reqs=ssl.CERT_REQUIRED)
        self.client.reconnect_delay_set(1, 30)
        self.client.connect_async(os.getenv("MQTT_HOST", "mqtt-broker"),
                                  int(os.getenv("MQTT_PORT", "1883")), 30)
        self.client.loop_start()

    def emit(self, values, online=True, frozen=False):
        if not online:
            return
        if not frozen or self.previous is None:
            self.sequence += 1
            self.previous = {"schema_version": 1, "device_id": self.device_id,
                             "category": self.category, "boot_id": self.boot_id,
                             "sequence": self.sequence,
                             "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                             **values}
        if self.client.is_connected():
            self.client.publish(self.topic, json.dumps(self.previous, allow_nan=False),
                                qos=0, retain=False)

    def close(self):
        self.client.disconnect()
        self.client.loop_stop()
