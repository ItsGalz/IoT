from django.contrib import admin
from django.utils.html import format_html
from .models import Municipio, DatoSensor, Alerta
from django.utils import timezone
from datetime import timedelta

@admin.register(Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'codigo', 'activo', 'total_datos', 'ultima_actualizacion']
    list_filter = ['activo', 'nombre']
    search_fields = ['nombre', 'codigo']
    list_editable = ['activo']
    actions = ['activar_municipios', 'desactivar_municipios']
    
    def total_datos(self, obj):
        return DatoSensor.objects.filter(municipio=obj).count()
    total_datos.short_description = '📊 Total Datos'
    
    def ultima_actualizacion(self, obj):
        ultimo_dato = DatoSensor.objects.filter(municipio=obj).order_by('-timestamp').first()
        return ultimo_dato.timestamp if ultimo_dato else 'Nunca'
    ultima_actualizacion.short_description = '🕒 Última Actualización'
    
    def activar_municipios(self, request, queryset):
        updated = queryset.update(activo=True)
        self.message_user(request, f'✅ {updated} municipios activados')
    activar_municipios.short_description = "Activar municipios seleccionados"
    
    def desactivar_municipios(self, request, queryset):
        updated = queryset.update(activo=False)
        self.message_user(request, f'✅ {updated} municipios desactivados')
    desactivar_municipios.short_description = "Desactivar municipios seleccionados"

@admin.register(DatoSensor)
class DatoSensorAdmin(admin.ModelAdmin):
    list_display = ['municipio', 'temperatura_formateada', 'humedad_formateada', 
                    'radiacion_formateada', 'timestamp', 'es_reciente']
    list_filter = ['municipio', 'timestamp']
    search_fields = ['municipio__nombre']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    
    def temperatura_formateada(self, obj):
        if obj.temperatura is not None:
            color = '#e74c3c' if obj.temperatura > 35 or obj.temperatura < 15 else '#27ae60'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{} °C</span>',
                color,
                f"{obj.temperatura:.1f}"
            )
        return '--'
    temperatura_formateada.short_description = '🌡️ Temperatura'
    
    def humedad_formateada(self, obj):
        if obj.humedad is not None:
            color = '#e74c3c' if obj.humedad > 80 or obj.humedad < 20 else '#27ae60'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{} %</span>',
                color,
                f"{obj.humedad:.1f}"
            )
        return '--'
    humedad_formateada.short_description = '💧 Humedad'
    
    def radiacion_formateada(self, obj):
        if obj.radiacion is not None:
            color = '#e74c3c' if obj.radiacion > 1200 else '#27ae60'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{} W/m²</span>',
                color,
                f"{obj.radiacion:.1f}"
            )
        return '--'
    radiacion_formateada.short_description = '☀️ Radiación'
    
    def es_reciente(self, obj):
        es_reciente = timezone.now() - obj.timestamp < timedelta(minutes=5)
        icono = '🟢' if es_reciente else '⚫'
        texto = 'Ahora' if es_reciente else 'Antiguo'
        return format_html('<span style="font-size: 1.2em;">{} {}</span>', icono, texto)
    es_reciente.short_description = '🕒 Estado'
    
    def has_add_permission(self, request):
        return False  # Los datos solo vienen de MQTT

@admin.register(Alerta)
class AlertaAdmin(admin.ModelAdmin):
    list_display = ['municipio', 'tipo_dato', 'valor_formateado', 'tipo_alerta', 'timestamp', 'leida', 'acciones']
    list_filter = ['tipo_alerta', 'leida', 'tipo_dato', 'municipio', 'timestamp']
    search_fields = ['municipio__nombre', 'mensaje']
    readonly_fields = ['timestamp']
    actions = ['marcar_como_leidas', 'marcar_como_no_leidas']
    list_editable = ['leida']
    
    def valor_formateado(self, obj):
        color = '#e74c3c' if obj.tipo_alerta == 'ALTO' else '#3498db'
        
        # Obtener unidad según tipo de dato
        unidades = {
            'temperatura': '°C',
            'humedad': '%',
            'radiacion': 'W/m²',
            'iluminacion': 'lx',
            'presion': 'hPa'
        }
        unidad = unidades.get(obj.tipo_dato, '')
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} {}</span>',
            color,
            f"{obj.valor:.1f}",
            unidad
        )
    valor_formateado.short_description = '📊 Valor'
    
    def acciones(self, obj):
        if not obj.leida:
            return format_html(
                '<a class="button" href="/admin/monitoreo/alerta/{}/change/" style="background: #667eea; color: white; padding: 5px 10px; border-radius: 4px; text-decoration: none;">👁️ Ver</a>',
                obj.id
            )
        return '✅ Leída'
    acciones.short_description = '⚡ Acciones'
    
    def marcar_como_leidas(self, request, queryset):
        updated = queryset.update(leida=True)
        self.message_user(request, f'✅ {updated} alertas marcadas como leídas')
    marcar_como_leidas.short_description = "Marcar alertas seleccionadas como leídas"
    
    def marcar_como_no_leidas(self, request, queryset):
        updated = queryset.update(leida=False)
        self.message_user(request, f'✅ {updated} alertas marcadas como no leídas')
    marcar_como_no_leidas.short_description = "Marcar alertas seleccionadas como no leídas"

# Personalizar el admin site
admin.site.site_header = "Dashboard IoT Sonora - Administración"
admin.site.site_title = "Sistema de Monitoreo IoT"
admin.site.index_title = "Panel de Administración"