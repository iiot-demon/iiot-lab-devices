# Android accelerometer client

The supplied `iiot-ot-lab.tar(1).gz` archive did **not** contain the native Android (Java/Gradle) application source. This folder is reserved for its eventual import; no placeholder or guessed Android code has been published as the original app.

The existing Android client should connect to the **Raspberry Pi Wi-Fi access point**, sending JSON UDP datagrams to the Pi's Wi-Fi address (expected `192.168.20.1:5005`, subject to real hotspot configuration). It must **not** send to the Debian VM or Bluetooth PAN.

The wire format is defined in `../contracts/accelerometer-payload.schema.json`. Its expected nominal rate is ~10Hz, which is not sufficient for professional vibration spectral analysis. The receiver and MQTT forwarding process belong in `iiot-lab-gateway`, not here.

When importing the source, retain its Gradle wrapper, AndroidManifest permissions, and build configuration (excluding signing credentials and local.properties).
