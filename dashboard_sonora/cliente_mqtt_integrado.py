import random
import time
import paho.mqtt.client as mqtt_client
import threading
import os
import sys
import django

# Configurar Django para poder usar los modelos
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dashboard_sonora.settings')
django.setup()

# Ahora importar modelos Django y cache
from django.core.cache import cache
from monitoreo.models import Municipio, DatoSensor, Alerta
from django.utils import timezone

# Configuración MQTT
broker = 'broker.emqx.io'
port = 1883
client_id = f'python-mqtt-sonora-{random.randint(1000, 9999)}'
WILDCARD = "sonora/#"
MUNICIPIOS_VALIDOS = ['hermosillo', 'nogales', 'ciudad_obregon', 'navojoa', 'guaymas']
TIPOS_DATO_VALIDOS = ['temperatura', 'humedad', 'iluminacion']

def actualizar_cache(municipio_nombre, tipo_dato, valor):
    """Actualiza el cache de Django - VERSIÓN CORREGIDA"""
    try:
        # Obtener cache actual o crear nuevo
        ultimos_datos = cache.get('ultimos_datos', {})
        print(f"DEBUG CACHE - Cache antes: {ultimos_datos}")
        
        # Inicializar municipio si no existe
        if municipio_nombre not in ultimos_datos:
            ultimos_datos[municipio_nombre] = {}
        
        # Actualizar valor
        ultimos_datos[municipio_nombre][tipo_dato] = valor
        
        # Guardar en cache con timeout más largo
        cache.set('ultimos_datos', ultimos_datos, 300)  # 5 minutos
        print(f"DEBUG CACHE - Cache después: {ultimos_datos}")
        
        # También guardar dato individual
        cache_key = f"{municipio_nombre}_{tipo_dato}"
        cache.set(cache_key, {
            'valor': valor,
            'timestamp': timezone.now().isoformat(),
            'municipio': municipio_nombre,
            'tipo': tipo_dato
        }, 300)
        
        print(f"DEBUG CACHE - Actualizado: {municipio_nombre}.{tipo_dato} = {valor}")
        
    except Exception as e:
        print(f"ERROR CACHE - Error actualizando cache: {e}")

def guardar_en_bd(municipio_nombre, tipo_dato, valor):
    """Guarda el dato en la base de datos Django"""
    try:
        # Obtener o crear municipio
        municipio, created = Municipio.objects.get_or_create(
            nombre=municipio_nombre,
            defaults={'codigo': municipio_nombre.lower()}
        )
        
        # Crear registro de dato
        DatoSensor.objects.create(
            municipio=municipio,
            tipo_dato=tipo_dato,
            valor=valor
        )
        
        print(f"DATO BD - Guardado: {municipio_nombre} - {tipo_dato}: {valor}")
        
    except Exception as e:
        print(f"ERROR BD - Error guardando en BD: {e}")

def procesar_dato_mqtt(topic, payload):
    """Procesa un dato MQTT y lo guarda en Django"""
    try:
        # Procesar el tópico: sonora/municipio/tipo_dato
        parts = topic.split('/')
        if len(parts) >= 3:
            municipio_nombre = parts[1].lower()
            tipo_dato = parts[2].lower()
            
            # NORMALIZAR NOMBRES: 'cajeme' se guarda como 'ciudad_obregon'
            mapeo_normalizacion = {
                'cajeme': 'ciudad_obregon',
                # Puedes agregar más mapeos si es necesario
            }
            
            # Normalizar el nombre
            municipio_normalizado = mapeo_normalizacion.get(municipio_nombre, municipio_nombre)
            
            # Filtrar solo municipios válidos (con nombres normalizados)
            if municipio_normalizado not in MUNICIPIOS_VALIDOS:
                print(f"Municipio no valido (despues de normalizar): {municipio_normalizado}")
                return
            
            if tipo_dato not in TIPOS_DATO_VALIDOS:
                print(f"FILTRO - Tipo dato no valido: {tipo_dato}")
                return
            
            # Intentar convertir a float
            try:
                valor = float(payload)
            except ValueError:
                # Si no es número, intentar mapear texto
                texto = payload.lower()
                mapeo_valores = {
                    'buena': 25.0, 'excelente': 30.0, 'mala': 15.0,
                    'alta': 35.0, 'baja': 10.0, 'normal': 22.0,
                    'ok': 20.0, 'perfecto': 28.0, 'regular': 18.0,
                    'offline': 0.0, 'online': 1.0
                }
                valor = mapeo_valores.get(texto, 0.0)
                print(f"CONVERSION - Texto '{texto}' convertido a: {valor}")
            
            print(f"PROCESANDO - Valor final: {valor}")
            
            # Guardar en base de datos
            guardar_en_bd(municipio_nombre, tipo_dato, valor)
            
            
            actualizar_cache(municipio_nombre, tipo_dato, valor)
            
    except Exception as e:
        print(f"ERROR PROCESAR - Error procesando dato: {e}")

def connect_mqtt():
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            print(f"✅ MQTT - Conectado al broker. Suscrito a: {WILDCARD}")
            print(f"✅ MQTT - Municipios validos: {MUNICIPIOS_VALIDOS}")
            print(f"✅ MQTT - Tipos validos: {TIPOS_DATO_VALIDOS}")
            
            # Verificar cache actual
            ultimos_datos = cache.get('ultimos_datos', {})
            print(f"✅ MQTT - Cache inicial: {ultimos_datos}")
        else:
            print(f"❌ MQTT - Error conexion: {rc}")

    client = mqtt_client.Client(client_id)
    client.on_connect = on_connect
    client.connect(broker, port)
    return client

def on_message(client, userdata, message):
    topic = message.topic
    payload = message.payload.decode()
    
    print(f"📨 MQTT - Mensaje recibido: {topic} -> {payload}")
    
    # Procesar el dato en un hilo separado
    threading.Thread(target=procesar_dato_mqtt, args=(topic, payload)).start()

def run():
    print("🚀 Iniciando cliente MQTT...")
    print(f"🔗 Broker: {broker}:{port}")
    print(f"📡 Suscrito a: {WILDCARD}")
    
    client = connect_mqtt()
    client.on_message = on_message
    client.subscribe(WILDCARD)
    client.loop_forever()

if __name__ == '__main__':
    run()