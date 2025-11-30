"""
Configuración centralizada para el Dashboard IoT Sonora
"""

class MQTTConfig:
    """Configuración MQTT"""
    BROKER = "broker.hivemq.com"
    PORT = 1883
    TOPIC = "sonora/#"
    CLIENT_ID = "dashboard_sonora_01"
    KEEPALIVE = 60
    QOS = 1  # Calidad de servicio
    
    # Reconexión
    MAX_RECONNECT_ATTEMPTS = 5
    RECONNECT_DELAY = 5

class AlertConfig:
    """Configuración de alertas"""
    UMBRALES = {
        'temperatura': {'min': 15, 'max': 40},
        'humedad': {'min': 20, 'max': 80},
        'iluminacion': {'min': 100, 'max': 2000},
        'presion': {'min': 900, 'max': 1100}
    }
    
    # Tiempo entre alertas repetidas (minutos)
    COOLDOWN_ALERTAS = 30

class CacheConfig:
    """Configuración de cache"""
    TIMEOUT_DATOS_TIEMPO_REAL = 300  # 5 minutos
    TIMEOUT_HISTORIAL = 3600  # 1 hora
    MAX_ENTRIES_HISTORIAL = 50

class APIConfig:
    """Configuración de APIs"""
    DEFAULT_LIMIT = 100
    MAX_LIMIT = 1000
    CORS_ORIGINS = ["http://localhost:3000", "http://127.0.0.1:8000"]

class DashboardConfig:
    """Configuración del dashboard"""
    UPDATE_INTERVAL = 3000  # 3 segundos
    CHART_HISTORY_LIMIT = 15
    MUNICIPIOS_PREDEFINIDOS = [
        'hermosillo', 'nogales', 'ciudad_obregon', 
        'navojoa', 'guaymas', 'cajeme', 'san_luis_rio_colorado'
    ]