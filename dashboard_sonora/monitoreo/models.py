from django.db import models
from django.utils import timezone

class Municipio(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    codigo = models.CharField(max_length=10, unique=True)
    activo = models.BooleanField(default=True)
    
    def __str__(self):
        return self.nombre
    
    class Meta:
        verbose_name = "Municipio"
        verbose_name_plural = "Municipios"

class DatoSensor(models.Model):
    TIPO_DATO_CHOICES = [
        ('temperatura', 'Temperatura'),
        ('humedad', 'Humedad'),
        ('radiacion', 'Radiación Solar'),
        ('iluminacion', 'Iluminación'),
        ('viento', 'Velocidad del Viento'),
        ('presion', 'Presión Atmosférica'),
        ('uv_index', 'Índice UV'),
        ('calidad_aire', 'Calidad del Aire'),
    ]
    
    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE)
    tipo_dato = models.CharField(max_length=20, choices=TIPO_DATO_CHOICES)
    valor = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Dato de Sensor"
        verbose_name_plural = "Datos de Sensores"
    
    def __str__(self):
        return f"{self.municipio.nombre} - {self.tipo_dato}: {self.valor}"

class Alerta(models.Model):
    TIPO_ALERTA_CHOICES = [
        ('BAJO', 'Valor Bajo'),
        ('ALTO', 'Valor Alto'),
    ]
    
    municipio = models.ForeignKey(Municipio, on_delete=models.CASCADE)
    tipo_dato = models.CharField(max_length=20, choices=DatoSensor.TIPO_DATO_CHOICES)
    valor = models.FloatField()
    mensaje = models.TextField()
    tipo_alerta = models.CharField(max_length=10, choices=TIPO_ALERTA_CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    leida = models.BooleanField(default=False)
    
    class Meta:
        ordering = ['-timestamp']
        verbose_name = "Alerta"
        verbose_name_plural = "Alertas"
    
    def __str__(self):
        return f"{self.municipio.nombre} - {self.tipo_alerta} - {self.tipo_dato}"