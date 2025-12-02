from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.core.cache import cache
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from datetime import timedelta
import json
from django.views.decorators.csrf import csrf_exempt
import random
from .models import Municipio, DatoSensor, Alerta
from .auth import es_administrador, es_usuario_avanzado

# Vistas principales

def dashboard(request):
    """Vista principal del dashboard"""
    # Obtener estadísticas
    total_municipios = Municipio.objects.count()
    total_datos = DatoSensor.objects.count()
    alertas_activas = Alerta.objects.filter(leida=False).count()
    
    # Lista de municipios para el template
    municipios_lista = ['hermosillo', 'nogales', 'ciudad_obregon', 'navojoa', 'guaymas']
    
    context = {
        'municipios': municipios_lista,
        'total_municipios': total_municipios,
        'total_datos': total_datos,
        'alertas_activas': alertas_activas,
        'user': request.user,  # Asegurar que el usuario esté en el contexto
    }
    return render(request, 'monitoreo/dashboard.html', context)

def municipio_detalle(request, municipio_nombre):
    """Vista detallada de un municipio específico"""
    municipio_nombre = municipio_nombre.lower()
    
    # Lista de municipios válidos
    municipios_validos = ['hermosillo', 'nogales', 'ciudad_obregon', 'navojoa', 'guaymas']
    
    if municipio_nombre not in municipios_validos:
        # Redirigir al dashboard si no es un municipio válido
        return render(request, 'monitoreo/dashboard.html')
    
    try:
        # Obtener o crear municipio
        municipio, created = Municipio.objects.get_or_create(
            nombre=municipio_nombre,
            defaults={'codigo': municipio_nombre}
        )
        
        # Obtener datos del cache
        ultimos_datos = cache.get('ultimos_datos', {})
        datos_municipio = ultimos_datos.get(municipio_nombre, {})
        
        # Obtener estadísticas
        total_datos = DatoSensor.objects.filter(municipio=municipio).count()
        alertas_municipio = Alerta.objects.filter(municipio=municipio, leida=False).count()
        
        # Obtener datos históricos recientes (últimas 24 horas)
        fecha_inicio = timezone.now() - timedelta(hours=24)
        datos_historicos = DatoSensor.objects.filter(
            municipio=municipio,
            timestamp__gte=fecha_inicio
        ).order_by('-timestamp')[:50]
        
        context = {
            'municipio': municipio,
            'total_datos': total_datos,
            'alertas_municipio': alertas_municipio,
            'datos_actuales': datos_municipio,
            'datos_historicos': datos_historicos,
        }
        return render(request, 'monitoreo/municipios.html', context)
    
    except Exception as e:
        print(f" Error en municipio_detalle: {e}")
        return render(request, 'monitoreo/dashboard.html')

# APIs de datos
def datos_tiempo_real(request):
    """API para obtener datos en tiempo real - VERSIÓN CORREGIDA"""
    try:
        from django.db.models import Max
        
        municipios_validos = ['hermosillo', 'nogales', 'ciudad_obregon', 'navojoa', 'guaymas']
        tipos_validos = ['temperatura', 'humedad', 'radiacion']
        
       
        mapeo_mqtt = {
            'ciudad_obregon': 'cajeme',  
        }
        
        ultimos_datos = {}
        
        for municipio_display in municipios_validos:
            # Determinar qué nombre buscar en la BD
            municipio_bd = mapeo_mqtt.get(municipio_display, municipio_display)
            
            for tipo in tipos_validos:
                try:
                    # Buscar el registro más reciente
                    ultimo_dato = DatoSensor.objects.filter(
                        municipio__nombre=municipio_bd,
                        tipo_dato=tipo
                    ).order_by('-timestamp').first()
                    
                    if ultimo_dato:
                        if municipio_display not in ultimos_datos:
                            ultimos_datos[municipio_display] = {}
                        ultimos_datos[municipio_display][tipo] = ultimo_dato.valor
                    else:
                        # Si no encuentra datos con el nombre mapeado, intentar con el nombre original
                        if municipio_bd != municipio_display:
                            ultimo_dato = DatoSensor.objects.filter(
                                municipio__nombre=municipio_display,
                                tipo_dato=tipo
                            ).order_by('-timestamp').first()
                            if ultimo_dato:
                                if municipio_display not in ultimos_datos:
                                    ultimos_datos[municipio_display] = {}
                                ultimos_datos[municipio_display][tipo] = ultimo_dato.valor
                                
                except Exception as e:
                    print(f"Error obteniendo {municipio_display}.{tipo}: {e}")
                    continue
        
        print(f"📡 Datos desde BD: {len(ultimos_datos)} municipios")
        
        # También verificar cache
        cache_datos = cache.get('ultimos_datos', {})
        if cache_datos:
            print(f"📡 También hay datos en cache: {len(cache_datos)} municipios")
            # Procesar cache con el mismo mapeo
            for municipio_cache, datos in cache_datos.items():
                # Encontrar el municipio de display correspondiente
                municipio_display = None
                if municipio_cache in ['cajeme']:
                    municipio_display = 'ciudad_obregon'
                elif municipio_cache in municipios_validos:
                    municipio_display = municipio_cache
                
                if municipio_display:
                    if municipio_display not in ultimos_datos:
                        ultimos_datos[municipio_display] = {}
                    for tipo, valor in datos.items():
                        if tipo in tipos_validos:
                            ultimos_datos[municipio_display][tipo] = valor
        
        return JsonResponse({
            'success': True,
            'timestamp': timezone.now().isoformat(),
            'data': ultimos_datos,
            'total_municipios': len(ultimos_datos)
        })
        
    except Exception as e:
        print(f"❌ Error en datos_tiempo_real: {e}")
        return JsonResponse({
            'success': False,
            'error': str(e),
            'timestamp': timezone.now().isoformat()
        })

def datos_historicos(request):
    """API para obtener datos históricos"""
    try:
        municipio = request.GET.get('municipio', '')
        tipo_dato = request.GET.get('tipo_dato', '')
        horas = int(request.GET.get('horas', 24))
        limite = int(request.GET.get('limite', 100))
        
        # Calcular fecha de inicio
        fecha_inicio = timezone.now() - timedelta(hours=horas)
        
        # Consultar datos históricos
        queryset = DatoSensor.objects.filter(
            timestamp__gte=fecha_inicio
        )
        
        if municipio:
            queryset = queryset.filter(municipio__nombre=municipio)
        if tipo_dato:
            queryset = queryset.filter(tipo_dato=tipo_dato)
        
        datos = list(queryset.values(
            'id', 'municipio__nombre', 'tipo_dato', 'valor', 'timestamp'
        )[:limite])
        
        # Formatear timestamp
        for dato in datos:
            dato['timestamp'] = dato['timestamp'].isoformat()
        
        return JsonResponse({
            'success': True,
            'count': len(datos),
            'parameters': {
                'municipio': municipio,
                'tipo_dato': tipo_dato,
                'horas': horas,
                'limite': limite
            },
            'data': datos
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def alertas(request):
    """API para obtener alertas"""
    try:
        leidas = request.GET.get('leidas', 'false').lower() == 'true'
        limite = int(request.GET.get('limite', 50))
        
        queryset = Alerta.objects.all()
        
        if not leidas:
            queryset = queryset.filter(leida=False)
        
        alertas_data = list(queryset.order_by('-timestamp').values(
            'id', 'municipio__nombre', 'tipo_dato', 'valor', 
            'mensaje', 'tipo_alerta', 'timestamp', 'leida'
        )[:limite])
        
        # Formatear timestamp
        for alerta in alertas_data:
            alerta['timestamp'] = alerta['timestamp'].isoformat()
        
        return JsonResponse({
            'success': True,
            'count': len(alertas_data),
            'alertas': alertas_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

@csrf_exempt
def marcar_alerta_leida(request, alerta_id):
    """API para marcar alerta como leída"""
    if request.method == 'POST':
        try:
            alerta = Alerta.objects.get(id=alerta_id)
            alerta.leida = True
            alerta.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Alerta marcada como leída'
            })
        except Alerta.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Alerta no encontrada'
            }, status=404)
    else:
        return JsonResponse({
            'success': False,
            'error': 'Método no permitido'
        }, status=405)

def exportar_datos(request):
    """API para exportar datos en diferentes formatos"""
    try:
        formato = request.GET.get('formato', 'json')
        municipio = request.GET.get('municipio', '')
        tipo_dato = request.GET.get('tipo_dato', '')
        fecha_inicio = request.GET.get('fecha_inicio', '')
        fecha_fin = request.GET.get('fecha_fin', '')
        
        # Construir queryset
        queryset = DatoSensor.objects.all()
        
        if municipio:
            queryset = queryset.filter(municipio__nombre=municipio)
        if tipo_dato:
            queryset = queryset.filter(tipo_dato=tipo_dato)
        if fecha_inicio:
            queryset = queryset.filter(timestamp__gte=fecha_inicio)
        if fecha_fin:
            queryset = queryset.filter(timestamp__lte=fecha_fin)
        
        datos = list(queryset.order_by('-timestamp').values(
            'municipio__nombre', 'tipo_dato', 'valor', 'timestamp'
        )[:1000])  # Límite por seguridad
        
        if formato == 'csv':
            # Generar CSV
            import csv
            
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="datos_sensores.csv"'
            
            writer = csv.writer(response)
            writer.writerow(['Municipio', 'Tipo Dato', 'Valor', 'Timestamp'])
            
            for dato in datos:
                writer.writerow([
                    dato['municipio__nombre'],
                    dato['tipo_dato'],
                    dato['valor'],
                    dato['timestamp']
                ])
            
            return response
        
        else:  # JSON por defecto
            return JsonResponse({
                'success': True,
                'count': len(datos),
                'format': formato,
                'data': datos
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

def estadisticas(request):
    """API para obtener estadísticas del sistema"""
    try:
        total_municipios = Municipio.objects.count()
        total_datos = DatoSensor.objects.count()
        total_alertas = Alerta.objects.count()
        alertas_activas = Alerta.objects.filter(leida=False).count()
        
        # Datos del último día
        ultimo_dia = timezone.now() - timedelta(days=1)
        datos_ultimo_dia = DatoSensor.objects.filter(timestamp__gte=ultimo_dia).count()
        
        # Municipios activos (con datos en las últimas 2 horas)
        dos_horas = timezone.now() - timedelta(hours=2)
        municipios_activos = Municipio.objects.filter(
            datosensor__timestamp__gte=dos_horas
        ).distinct().count()
        
        return JsonResponse({
            'success': True,
            'estadisticas': {
                'total_municipios': total_municipios,
                'municipios_activos': municipios_activos,
                'total_datos': total_datos,
                'datos_ultimo_dia': datos_ultimo_dia,
                'total_alertas': total_alertas,
                'alertas_activas': alertas_activas
            },
            'timestamp': timezone.now().isoformat()
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })

# Vista de documentación API
def api_docs(request):
    """Vista de documentación de la API"""
    return render(request, 'monitoreo/api_docs.html')


"""
@login_required
@es_administrador
def panel_administracion(request):
    # Panel avanzado de administración
    from django.db.models import Count, Avg, Max, Min
    from datetime import datetime, timedelta
    
    hoy = datetime.now().date()
    semana_pasada = hoy - timedelta(days=7)
    
    stats = {
        'municipios_totales': Municipio.objects.count(),
        'datos_hoy': DatoSensor.objects.filter(timestamp__date=hoy).count(),
        'alertas_activas': Alerta.objects.filter(leida=False).count(),
        'top_municipios': Municipio.objects.annotate(
            total_datos=Count('datosensor')
        ).order_by('-total_datos')[:5],
        'promedios': DatoSensor.objects.filter(
            timestamp__date__gte=semana_pasada
        ).values('tipo_dato').annotate(
            avg=Avg('valor'),
            max=Max('valor'),
            min=Min('valor')
        )
    }
    
    return render(request, 'monitoreo/panel_administracion.html', {'stats': stats})
"""