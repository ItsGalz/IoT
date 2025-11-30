import paho.mqtt.client as mqtt
import time

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("✅ CONECTADO al broker")
        client.subscribe("sonora/#")
        print("✅ SUSCRITO a sonora/#")
    else:
        print(f"❌ Error de conexión: {rc}")

def on_message(client, userdata, msg):
    print(f"📨 MENSAJE RECIBIDO: {msg.topic} = {msg.payload.decode()}")

client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

print("🔗 Conectando a broker.hivemq.com...")
client.connect("broker.hivemq.com", 1883, 60)
client.loop_start()

print("📡 Escuchando mensajes... (Presiona Ctrl+C para detener)")
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    client.disconnect()
    print("🔌 Desconectado")