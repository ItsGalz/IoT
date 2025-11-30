from django.contrib import admin
from django.utils.html import format_html
from .models import Municipio, DatoSensor, Alerta

@admin.register(Municipio)
class MunicipioAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'codigo', 'activo', 'total_datos', 'ultima_actualizacion']
    list_filter = ['activo', 'nombre']
    search_fields = ['nombre', 'codigo']
    list_editable = ['activo']
    actions = ['activar_municipios', 'desactivar_municipios']
    
    def total_datos(self, obj):
        return obj.datosensor_set.count()
    total_datos.short_description = '📊 Total Datos'
    
    def ultima_actualizacion(self, obj):
        ultimo_dato = obj.datosensor_set.order_by('-timestamp').first()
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
    list_display = ['municipio', 'tipo_dato', 'valor_formateado', 'timestamp', 'es_reciente']
    list_filter = ['tipo_dato', 'municipio', 'timestamp']
    search_fields = ['municipio__nombre']
    readonly_fields = ['timestamp']
    date_hierarchy = 'timestamp'
    
    def valor_formateado(self, obj):
        color = '#e74c3c' if self._es_valor_extremo(obj) else '#27ae60'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            f"{obj.valor} {self._get_unidad(obj.tipo_dato)}"
        )
    valor_formateado.short_description = '📈 Valor'
    
    def es_reciente(self, obj):
        from django.utils import timezone
        from datetime import timedelta
        es_reciente = timezone.now() - obj.timestamp < timedelta(hours=1)
        icono = '🟢' if es_reciente else '⚫'
        return format_html('<span style="font-size: 1.2em;">{}</span>', icono)
    es_reciente.short_description = '🕒 Reciente'
    
    def _es_valor_extremo(self, obj):
        umbrales = {
            'temperatura': (15, 40),
            'humedad': (20, 80),
            'iluminacion': (100, 2000)
        }
        if obj.tipo_dato in umbrales:
            min_val, max_val = umbrales[obj.tipo_dato]
            return obj.valor < min_val or obj.valor > max_val
        return False
    
    def _get_unidad(self, tipo_dato):
        unidades = {
            'temperatura': '°C',
            'humedad': '%',
            'iluminacion': 'lx',
            'presion': 'hPa'
        }
        return unidades.get(tipo_dato, '')
    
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
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            f"{obj.valor} {self._get_unidad(obj.tipo_dato)}"
        )
    valor_formateado.short_description = '📊 Valor'
    
    def acciones(self, obj):
        if not obj.leida:
            return format_html(
                '<a class="button" href="/admin/monitoreo/alerta/{}/change/">👁️ Ver</a>',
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
    
    def _get_unidad(self, tipo_dato):
        unidades = {
            'temperatura': '°C',
            'humedad': '%',
            'iluminacion': 'lx'
        }
        return unidades.get(tipo_dato, '')

# Personalizar el admin site
admin.site.site_header = "Dashboard IoT Sonora - Administración"
admin.site.site_title = "Sistema de Monitoreo IoT"
admin.site.index_title = "Panel de Administración"