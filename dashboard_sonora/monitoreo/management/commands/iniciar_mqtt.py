# monitoreo/management/commands/iniciar_mqtt.py
from django.core.management.base import BaseCommand
from dashboard_sonora.mqtt_client import mqtt_client_instance
import time
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Inicia el cliente MQTT para recibir datos de sensores'
    
    def handle(self, *args, **options):
        self.stdout.write('Iniciando cliente MQTT...')
        
        # Conectar al broker
        if mqtt_client_instance.connect():
            self.stdout.write('Cliente MQTT iniciado exitosamente')
            
            # Acceder a WILDCARD importándola directamente
            from dashboard_sonora.mqtt_client import WILDCARD
            self.stdout.write(f'Suscrito a: {WILDCARD}')
            self.stdout.write('Esperando mensajes MQTT...')
            self.stdout.write('Presiona Ctrl+C para detener')
            
            try:
                while True:
                    if mqtt_client_instance.is_connected:
                        time.sleep(1)
                    else:
                        logger.warning("Cliente desconectado, intentando reconectar...")
                        time.sleep(5)
            except KeyboardInterrupt:
                self.stdout.write('Deteniendo cliente MQTT...')
                mqtt_client_instance.disconnect()
                self.stdout.write('Cliente MQTT detenido')
        else:
            self.stdout.write('No se pudo iniciar el cliente MQTT')