from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import Group

def es_administrador(user):
    """Verifica si el usuario es administrador"""
    if not user.is_authenticated:
        return False
    return user.is_staff or user.groups.filter(name='Administradores').exists()

def es_usuario_avanzado(user):
    """Verifica si el usuario tiene permisos avanzados"""
    if not user.is_authenticated:
        return False
    return user.is_staff or user.groups.filter(name__in=['Administradores', 'Usuarios Avanzados']).exists()

def grupo_requerido(nombre_grupo):
    """Decorator para requerir pertenecer a un grupo específico"""
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if request.user.is_authenticated and request.user.groups.filter(name=nombre_grupo).exists():
                return view_func(request, *args, **kwargs)
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden("No tienes permisos para acceder a esta página.")
        return wrapper
    return decorator