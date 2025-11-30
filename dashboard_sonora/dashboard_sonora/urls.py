from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.http import JsonResponse

# Vista simple para documentación API
def api_documentation(request):
    return JsonResponse({
        'message': 'API Dashboard IoT Sonora',
        'endpoints': {
            'datos_tiempo_real': '/api/datos-tiempo-real/',
            'datos_historicos': '/api/datos-historicos/',
            'estadisticas': '/api/estadisticas/',
            'alertas': '/api/alertas/',
            'exportar': '/api/exportar/',
        },
        'documentation': '/api/docs/'
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('monitoreo.urls')),
    
    # Documentación API simple
    path('api/', api_documentation, name='api-root'),
    
    # Redirección principal al dashboard
    path('api/docs/', RedirectView.as_view(url='/', permanent=False)),
]