# monitoreo/management/commands/iniciar_mqtt.py
import time
import signal
import sys
from django.core.management.base import BaseCommand
from django.conf import settings
import django
import os

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dashboard_sonora.settings')
django.setup()

class Command(BaseCommand):
    help = 'Inicia el cliente MQTT para el dashboard de Sonora'
    
    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🚀 Iniciando cliente MQTT...')
        )
        
        # Importar después de configurar Django
        from dashboard_sonora.mqtt_client import MQTTClient
        
        mqtt_client = MQTTClient()
        
        if mqtt_client.connect():
            self.stdout.write(
                self.style.SUCCESS('✅ Cliente MQTT iniciado correctamente')
            )
            self.stdout.write('📡 Escuchando mensajes MQTT en tópico: sonora/#')
            self.stdout.write('📍 Broker: broker.hivemq.com:1883')
            self.stdout.write('⏹️  Presiona Ctrl+C para detener\n')
            
            # Manejar señal de interrupción
            def signal_handler(sig, frame):
                self.stdout.write(
                    self.style.WARNING('\n🛑 Deteniendo cliente MQTT...')
                )
                mqtt_client.disconnect()
                self.stdout.write(
                    self.style.SUCCESS('✅ Cliente MQTT detenido correctamente')
                )
                sys.exit(0)
            
            signal.signal(signal.SIGINT, signal_handler)
            
            try:
                # Mantener el cliente ejecutándose
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                signal_handler(None, None)
        else:
            self.stdout.write(
                self.style.ERROR('❌ No se pudo iniciar el cliente MQTT')
            )