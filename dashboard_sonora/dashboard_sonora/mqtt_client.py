# dashboard_sonora/mqtt_client.py
import random
import time
import paho.mqtt.client as mqtt_client
import django
import os
import sys
import logging
import re

# Configurar Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dashboard_sonora.settings')
django.setup()

# Ahora importar modelos Django
from django.core.cache import cache
from monitoreo.models import Municipio, DatoSensor, Alerta
from django.utils import timezone

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuración MQTT
broker = 'broker.emqx.io'
port = 1883
client_id = f'python-mqtt-sonora-{random.randint(1000, 9999)}'
WILDCARD = "sonora/#"

class MQTTClient:
    def __init__(self):
        self.client = mqtt_client.Client(client_id)
        self.is_connected = False
        
        # Configurar callbacks
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.is_connected = True
            logger.info(f"Conectado al broker. Suscrito a: {WILDCARD}")
            # Suscribirse
            client.subscribe(WILDCARD)
        else:
            self.is_connected = False
            logger.error(f"Error de conexion: {rc}")
    
    def on_disconnect(self, client, userdata, rc):
        self.is_connected = False
        if rc != 0:
            logger.warning("Desconexion inesperada")
            self.reconnect()
        else:
            logger.info("Desconexion normal")
    
    def on_message(self, client, userdata, message):
        try:
            topic = message.topic
            payload = message.payload.decode()
            
            logger.info(f"Mensaje MQTT recibido: {topic} -> {payload}")
            
            # DEBUG: Mostrar payload crudo
            print(f"\n" + "="*60)
            print(f"MENSAJE CRUDO RECIBIDO:")
            print(f"   Topic: {topic}")
            print(f"   Payload: '{payload}'")
            print(f"   Longitud: {len(payload)} caracteres")
            print("="*60)
            
            # Procesar el tópico: sonora/municipio/tipo_dato
            parts = topic.split('/')
            if len(parts) >= 3:
                municipio_nombre = parts[1].lower()
                tipo_dato = parts[2].lower()
                
                # Municipios válidos
                municipios_validos = ['hermosillo', 'nogales', 'cajeme', 'ciudad_obregon', 'navojoa', 'guaymas']
                
                # Tipos de datos válidos
                tipos_validos = [
                    'temperatura', 'humedad', 'iluminacion', 'radiacion',
                    'viento', 'presion', 'uv_index', 'calidad_aire'
                ]
                
                # Filtrar municipio
                if municipio_nombre not in municipios_validos:
                    logger.debug(f"Ignorando municipio no valido: {municipio_nombre}")
                    return
                
                # Filtrar tipo de dato
                if tipo_dato not in tipos_validos:
                    logger.debug(f"Ignorando tipo dato no valido: {tipo_dato}")
                    return
                
                valor = None
                
                print(f"\nPROCESANDO {municipio_nombre}.{tipo_dato}:")
                print(f"   Payload original: '{payload}'")
                
                # ESPECIAL PARA RADIACION: Extraer número aunque tenga "W/m²"
                if tipo_dato == 'radiacion':
                    # Método 1: Eliminar unidades comunes y espacios
                    payload_limpio = payload
                    
                    # Eliminar unidades de radiación
                    unidades_radiacion = ['w/m²', 'w/m2', 'w/m^2', 'watts/m2', 'watts/m²', 'w m-2']
                    for unidad in unidades_radiacion:
                        payload_limpio = payload_limpio.lower().replace(unidad, '')
                    
                    # Eliminar espacios extras
                    payload_limpio = payload_limpio.strip()
                    
                    print(f"   Payload limpio (sin unidades): '{payload_limpio}'")
                    
                    # Buscar número en el texto limpio
                    match = re.search(r'-?\d+\.?\d*', payload_limpio)
                    if match:
                        try:
                            valor = float(match.group())
                            print(f"   EXITO - Radiacion extraida: {valor} W/m²")
                            print(f"   (Se encontro: '{match.group()}' en '{payload_limpio}')")
                        except ValueError:
                            print(f"   ERROR - No se pudo convertir: '{match.group()}'")
                            valor = 0.0
                    else:
                        print(f"   ERROR - No se encontro numero en: '{payload_limpio}'")
                        valor = 0.0
                        
                else:
                    # Para otros tipos de datos (temperatura, humedad, etc.)
                    # 1. Intentar extraer número usando regex
                    numeros = re.findall(r'-?\d+\.?\d*', payload)
                    
                    if numeros:
                        # Tomar el primer número encontrado
                        try:
                            valor = float(numeros[0])
                            print(f"   EXITO - Numero extraido con regex: {valor}")
                        except ValueError:
                            print(f"   ERROR convirtiendo numero: {numeros[0]}")
                            valor = None
                    
                    # 2. Si no se encontró número o conversión falló
                    if valor is None:
                        # Intentar convertir el payload completo
                        try:
                            valor = float(payload.strip())
                            print(f"   EXITO - Conversion directa: {valor}")
                        except ValueError:
                            # Si no es número, mapear texto a valores
                            texto = payload.lower().strip()
                            mapeo_valores = {
                                'buena': 25.0, 'excelente': 30.0, 'mala': 15.0,
                                'alta': 35.0, 'baja': 10.0, 'normal': 22.0,
                                'moderada': 20.0, 'perfecto': 28.0, 'regular': 18.0,
                                'offline': 0.0, 'online': 1.0,
                                'bajo': 3.0, 'medio': 6.0, 'alto': 8.0, 
                                'muy alto': 10.0, 'extremo': 12.0
                            }
                            valor = mapeo_valores.get(texto, 0.0)
                            if valor != 0.0:
                                print(f"   EXITO - Texto mapeado: '{texto}' -> {valor}")
                            else:
                                print(f"   ERROR - Texto no reconocido: '{texto}', usando 0.0")
                
                # Si tenemos un valor, procesarlo
                if valor is not None:
                    logger.info(f"Procesando: {municipio_nombre} - {tipo_dato}: {valor}")
                    
                    # Guardar en base de datos
                    self.guardar_dato(municipio_nombre, tipo_dato, valor)
                    
                    # Actualizar cache
                    self.actualizar_cache(municipio_nombre, tipo_dato, valor)
                else:
                    logger.error(f"No se pudo obtener valor para {municipio_nombre}.{tipo_dato}")
                    
        except Exception as e:
            logger.error(f"Error procesando mensaje: {e}")
            import traceback
            traceback.print_exc()
    
    def guardar_dato(self, municipio_nombre, tipo_dato, valor):
        try:
            # Obtener o crear municipio
            municipio, created = Municipio.objects.get_or_create(
                nombre=municipio_nombre,
                defaults={
                    'codigo': municipio_nombre.upper()[:10],
                    'activo': True
                }
            )
            
            print(f"\n" + "="*60)
            print(f"INTENTANDO GUARDAR EN BD:")
            print(f"   Municipio: {municipio_nombre}")
            print(f"   Tipo dato: {tipo_dato}")
            print(f"   Valor: {valor}")
            print(f"   Timestamp: {timezone.now()}")
            print("="*60)
            
            # Crear registro de dato
            dato = DatoSensor.objects.create(
                municipio=municipio,
                tipo_dato=tipo_dato,
                valor=valor
            )
            
            print(f"EXITO - Guardado en BD: {municipio_nombre}.{tipo_dato} = {valor}")
            print(f"   ID del registro: {dato.id}")
            
            # Verificar que realmente se guardó
            verificar = DatoSensor.objects.filter(id=dato.id).exists()
            print(f"   Verificacion en BD: {'EXISTE' if verificar else 'NO EXISTE'}")
            
            # También verificar si hay alertas que generar
            self.verificar_alertas(municipio, tipo_dato, valor)
            
        except Exception as e:
            print(f"ERROR BD: {e}")
            import traceback
            traceback.print_exc()
    
    def verificar_alertas(self, municipio, tipo_dato, valor):
        """Verificar si el valor genera una alerta"""
        try:
            umbrales = {
                'temperatura': {'min': 15, 'max': 40},
                'humedad': {'min': 20, 'max': 80},
                'radiacion': {'min': 50, 'max': 1200},
                'viento': {'min': 0, 'max': 50},
                'presion': {'min': 980, 'max': 1030},
                'uv_index': {'min': 0, 'max': 11}
            }
            
            if tipo_dato in umbrales:
                umbral = umbrales[tipo_dato]
                
                if valor < umbral['min']:
                    mensaje = f"{tipo_dato.capitalize()} bajo: {valor} (minimo: {umbral['min']})"
                    self.crear_alerta(municipio, tipo_dato, valor, 'BAJO', mensaje)
                    
                elif valor > umbral['max']:
                    mensaje = f"{tipo_dato.capitalize()} alto: {valor} (maximo: {umbral['max']})"
                    self.crear_alerta(municipio, tipo_dato, valor, 'ALTO', mensaje)
                    
        except Exception as e:
            logger.error(f"Error verificando alertas: {e}")
    
    def crear_alerta(self, municipio, tipo_dato, valor, tipo_alerta, mensaje):
        """Crear una alerta en la base de datos"""
        try:
            Alerta.objects.create(
                municipio=municipio,
                tipo_dato=tipo_dato,
                valor=valor,
                tipo_alerta=tipo_alerta,
                mensaje=mensaje
            )
            logger.warning(f"ALERTA CREADA: {municipio.nombre} - {tipo_dato} - {mensaje}")
        except Exception as e:
            logger.error(f"Error creando alerta: {e}")
    
    def actualizar_cache(self, municipio_nombre, tipo_dato, valor):
        """Actualiza el cache"""
        try:
            # Obtener cache actual
            ultimos_datos = cache.get('ultimos_datos', {})
            
            # Inicializar municipio si no existe
            if municipio_nombre not in ultimos_datos:
                ultimos_datos[municipio_nombre] = {}
            
            # Actualizar valor
            ultimos_datos[municipio_nombre][tipo_dato] = valor
            
            # Guardar en cache
            cache.set('ultimos_datos', ultimos_datos, 300)  # 5 minutos
            
            logger.info(f"Cache actualizado: {municipio_nombre}.{tipo_dato} = {valor}")
            
            # DEBUG: Mostrar cache actual
            print(f"CACHE ACTUALIZADO para {municipio_nombre}:")
            for key, val in ultimos_datos[municipio_nombre].items():
                print(f"   {key}: {val}")
            
        except Exception as e:
            logger.error(f"Error actualizando cache: {e}")
    
    def reconnect(self):
        """Reconexion automatica"""
        logger.info("Intentando reconexion...")
        time.sleep(5)
        self.connect()
    
    def connect(self):
        try:
            logger.info(f"Conectando a {broker}:{port}...")
            self.client.connect(broker, port, 60)
            self.client.loop_start()
            return True
        except Exception as e:
            logger.error(f"Error conectando: {e}")
            return False
    
    def disconnect(self):
        try:
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("Cliente MQTT desconectado")
        except Exception as e:
            logger.error(f"Error desconectando: {e}")

# Instancia global
mqtt_client_instance = MQTTClient()

# Función para iniciar el cliente
def start_mqtt_client():
    """Iniciar el cliente MQTT"""
    print("Iniciando cliente MQTT...")
    print(f"Broker: {broker}:{port}")
    print(f"Suscrito a: {WILDCARD}")
    print("="*50)
    
    if mqtt_client_instance.connect():
        print("Cliente MQTT iniciado correctamente")
        return True
    else:
        print("No se pudo iniciar el cliente MQTT")
        return False

# Si se ejecuta directamente
if __name__ == "__main__":
    start_mqtt_client()
    try:
        # Mantener el script corriendo
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        mqtt_client_instance.disconnect()
        print("\nCliente MQTT detenido")