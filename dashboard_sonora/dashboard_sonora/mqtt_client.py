import paho.mqtt.client as mqtt
import json
import django
import os
import sys
import logging
import time
from datetime import datetime

# Configurar logging robusto
logger = logging.getLogger(__name__)

class MQTTClient:
    def __init__(self):
        self.client = mqtt.Client()
        self.broker = "broker.hivemq.com"
        self.port = 1883
        self.topic = "sonora/#"
        self.is_connected = False
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5
        
        # Configurar callbacks robustos
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.client.on_subscribe = self.on_subscribe
        self.client.on_log = self.on_log
        
        # Configurar will message para detección de desconexión
        self.client.will_set("sonora/system/status", "offline", retain=True)
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.is_connected = True
            self.reconnect_attempts = 0
            logger.info("CONECTADO - Conectado exitosamente al broker MQTT")
            # Publicar estado online
            client.publish("sonora/system/status", "online", retain=True)
        else:
            self.is_connected = False
            error_codes = {
                1: "Protocol version incorrect",
                2: "Client identifier invalid",
                3: "Server unavailable",
                4: "Bad username or password",
                5: "Not authorized"
            }
            error_msg = error_codes.get(rc, f"Unknown error code: {rc}")
            logger.error(f"ERROR - Error de conexión: {error_msg}")
            
    def on_subscribe(self, client, userdata, mid, granted_qos):
        logger.info(f"SUSCRITO - Suscrito exitosamente al tópico: {self.topic}")
        
    def on_message(self, client, userdata, msg):
        try:
            logger.debug(f"MENSAJE - Recibido - Tópico: {msg.topic}, QoS: {msg.qos}")
            
            # Configurar Django
            from django.core.cache import cache
            from monitoreo.models import Municipio, DatoSensor, Alerta
            from django.utils import timezone
            
            # Procesar el tópico: sonora/municipio/tipo_dato
            parts = msg.topic.split('/')
            if len(parts) >= 3:
                municipio_nombre = parts[1].lower()
                tipo_dato = parts[2].lower()
                try:
                    valor = float(msg.payload.decode())
                except ValueError:
                    # Si no es número, intentar mapear texto a valores
                    texto = msg.payload.decode().lower()
                    mapeo_valores = {
                        'buena': 25.0, 'excelente': 30.0, 'mala': 15.0,
                        'alta': 35.0, 'baja': 10.0, 'normal': 22.0
                    }
                    valor = mapeo_valores.get(texto, 0.0)
                    logger.info(f"VALOR TEXTO CONVERTIDO: {texto} -> {valor}")
                
                logger.info(f"PROCESANDO - {municipio_nombre} - {tipo_dato}: {valor}")
                
                # Guardar en base de datos
                self.guardar_dato(municipio_nombre, tipo_dato, valor)
                
                # Actualizar cache
                self.actualizar_cache(municipio_nombre, tipo_dato, valor)
                
                # Verificar alertas
                self.verificar_alertas(municipio_nombre, tipo_dato, valor)
                
        except ValueError as e:
            logger.error(f"ERROR - Error parseando valor MQTT: {e}, Payload: {msg.payload}")
        except Exception as e:
            logger.error(f"ERROR - Error procesando mensaje MQTT: {e}")
    
    def on_disconnect(self, client, userdata, rc):
        self.is_connected = False
        if rc != 0:
            logger.warning("DESCONEXION - Desconexión inesperada del broker MQTT")
            self.reconnect_attempts += 1
            if self.reconnect_attempts <= self.max_reconnect_attempts:
                logger.info(f"RECONEXION - Intentando reconexión #{self.reconnect_attempts}...")
                self.reconnect()
        else:
            logger.info("DESCONEXION - Desconexión normal del broker MQTT")
    
    def on_log(self, client, userdata, level, buf):
        if level == mqtt.MQTT_LOG_DEBUG:
            logger.debug(f"MQTT Debug: {buf}")
        elif level == mqtt.MQTT_LOG_INFO:
            logger.info(f"MQTT Info: {buf}")
        elif level == mqtt.MQTT_LOG_WARNING:
            logger.warning(f"MQTT Warning: {buf}")
        elif level == mqtt.MQTT_LOG_ERR:
            logger.error(f"MQTT Error: {buf}")
    
    def guardar_dato(self, municipio_nombre, tipo_dato, valor):
        try:
            from monitoreo.models import Municipio, DatoSensor
            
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
            
            logger.info(f"GUARDADO - Dato guardado: {municipio_nombre} - {tipo_dato}: {valor}")
            
        except Exception as e:
            logger.error(f"ERROR - Error guardando en BD: {e}")
    
    def actualizar_cache(self, municipio_nombre, tipo_dato, valor):
        try:
            from django.core.cache import cache
            from django.utils import timezone
            
            # Cache individual por dato
            cache_key = f"ultimo_dato_{municipio_nombre}_{tipo_dato}"
            cache.set(cache_key, {
                'valor': valor,
                'timestamp': timezone.now().isoformat(),
                'municipio': municipio_nombre,
                'tipo_dato': tipo_dato
            }, 300)  # 5 minutos
            
            # Cache de últimos datos general
            ultimos_datos = cache.get('ultimos_datos', {})
            if municipio_nombre not in ultimos_datos:
                ultimos_datos[municipio_nombre] = {}
            ultimos_datos[municipio_nombre][tipo_dato] = valor
            cache.set('ultimos_datos', ultimos_datos, 300)
            
            # Cache de historial reciente (últimas 50 lecturas)
            historial_key = f"historial_{municipio_nombre}_{tipo_dato}"
            historial = cache.get(historial_key, [])
            historial.append({
                'valor': valor,
                'timestamp': timezone.now().isoformat()
            })
            # Mantener solo últimas 50 lecturas
            if len(historial) > 50:
                historial = historial[-50:]
            cache.set(historial_key, historial, 3600)  # 1 hora
            
            logger.debug(f"CACHE - Cache actualizado para {municipio_nombre}")
            
        except Exception as e:
            logger.error(f"ERROR - Error actualizando cache: {e}")
    
    def verificar_alertas(self, municipio_nombre, tipo_dato, valor):
        try:
            from monitoreo.models import Alerta, Municipio
            
            # Umbrales predefinidos
            umbrales = {
                'temperatura': {'min': 15, 'max': 40},
                'humedad': {'min': 20, 'max': 80},
                'iluminacion': {'min': 100, 'max': 2000}
            }
            
            if tipo_dato in umbrales:
                umbral = umbrales[tipo_dato]
                
                if valor < umbral['min'] or valor > umbral['max']:
                    # Crear alerta
                    municipio = Municipio.objects.get(nombre=municipio_nombre)
                    tipo_alerta = "BAJO" if valor < umbral['min'] else "ALTO"
                    mensaje = f"{tipo_dato} {tipo_alerta}: {valor} (Umbral: {umbral['min']}-{umbral['max']})"
                    
                    Alerta.objects.create(
                        municipio=municipio,
                        tipo_dato=tipo_dato,
                        valor=valor,
                        mensaje=mensaje,
                        tipo_alerta=tipo_alerta
                    )
                    
                    logger.warning(f"ALERTA - Alerta creada: {municipio_nombre} - {mensaje}")
                    
        except Exception as e:
            logger.error(f"ERROR - Error verificando alertas: {e}")
    
    def reconnect(self):
        """Reconexión automática con backoff"""
        try:
            delay = min(2 ** self.reconnect_attempts, 30)  # Exponential backoff, max 30s
            time.sleep(delay)
            self.connect()
        except Exception as e:
            logger.error(f"ERROR - Error en reconexión: {e}")
    
    def connect(self):
        try:
            logger.info(f"CONECTANDO - Conectando a {self.broker}:{self.port}...")
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_start()
            return True
        except Exception as e:
            logger.error(f"ERROR - Error conectando: {e}")
            return False
    
    def disconnect(self):
        try:
            self.client.publish("sonora/system/status", "offline", retain=True)
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("DESCONECTADO - Cliente MQTT desconectado correctamente")
        except Exception as e:
            logger.error(f"ERROR - Error desconectando: {e}")

# Instancia global del cliente MQTT
mqtt_client = MQTTClient()