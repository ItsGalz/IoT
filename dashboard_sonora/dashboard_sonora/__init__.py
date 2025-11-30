import threading
import time

def iniciar_cliente_mqtt_despues_de_carga():
    """Inicia el cliente MQTT después de que Django esté completamente cargado"""
    from django.apps import apps
    from .mqtt_client import MQTTClient
    
    # Esperar a que las apps estén listas
    while not apps.ready:
        time.sleep(0.1)
    
    try:
        # Crear e iniciar cliente MQTT
        mqtt_client = MQTTClient()
        mqtt_client.connect()
        print("MQTT - Cliente MQTT iniciado exitosamente")
    except Exception as e:
        print(f"ERROR - Error iniciando cliente MQTT: {e}")

# Iniciar en un hilo separado después de que Django cargue
try:
    threading.Thread(target=iniciar_cliente_mqtt_despues_de_carga, daemon=True).start()
except Exception as e:
    print(f"ERROR - Error iniciando hilo MQTT: {e}")