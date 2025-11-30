import json
import os
from datetime import datetime
from django.core.management.base import BaseCommand
from django.core import serializers
from monitoreo.models import DatoSensor, Municipio, Alerta

class Command(BaseCommand):
    help = 'Realiza backup de los datos del sistema'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--formato',
            type=str,
            default='json',
            choices=['json', 'xml'],
            help='Formato del backup (json o xml)'
        )
    
    def handle(self, *args, **options):
        formato = options['formato']
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Crear directorio de backups si no existe
        os.makedirs('backups', exist_ok=True)
        
        # Backup de datos de sensores
        datos = DatoSensor.objects.all()[:1000]  # Límite por seguridad
        municipios = Municipio.objects.all()
        alertas = Alerta.objects.all()[:500]
        
        filename = f"backups/backup_{timestamp}.{formato}"
        
        with open(filename, 'w', encoding='utf-8') as f:
            if formato == 'json':
                backup_data = {
                    'timestamp': timestamp,
                    'municipios': serializers.serialize('python', municipios),
                    'datos_sensores': serializers.serialize('python', datos),
                    'alertas': serializers.serialize('python', alertas),
                }
                json.dump(backup_data, f, indent=2, ensure_ascii=False)
            else:
                # XML format
                all_objects = list(municipios) + list(datos) + list(alertas)
                serialized_data = serializers.serialize('xml', all_objects)
                f.write(serialized_data)
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ Backup creado exitosamente: {filename}')
        )
        self.stdout.write(f'📊 Estadísticas del backup:')
        self.stdout.write(f'   - Municipios: {municipios.count()}')
        self.stdout.write(f'   - Datos sensores: {datos.count()}')
        self.stdout.write(f'   - Alertas: {alertas.count()}')