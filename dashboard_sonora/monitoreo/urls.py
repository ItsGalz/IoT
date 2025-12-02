from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    # Vistas principales
    path('', views.dashboard, name='dashboard'),
    path('municipio/<str:municipio_nombre>/', views.municipio_detalle, name='municipio_detalle'),
    
    # APIs de datos
    path('api/datos-tiempo-real/', views.datos_tiempo_real, name='datos_tiempo_real'),
    path('api/datos-historicos/', views.datos_historicos, name='datos_historicos'),
    path('api/estadisticas/', views.estadisticas, name='estadisticas'),
    
    # APIs de alertas
    path('api/alertas/', views.alertas, name='alertas'),
    path('api/alertas/<int:alerta_id>/leida/', views.marcar_alerta_leida, name='marcar_alerta_leida'),
    
    # Exportación
    path('api/exportar/', views.exportar_datos, name='exportar_datos'),
    
    # Documentación API
    path('api/docs/', views.api_docs, name='api_docs'),

    path('login/', auth_views.LoginView.as_view(template_name='monitoreo/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),

]