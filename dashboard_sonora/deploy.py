#!/usr/bin/env python
"""
Script de deployment automático para el Dashboard IoT Sonora
"""
import os
import sys
import subprocess
import django

def run_command(command, description):
    """Ejecuta un comando del sistema con manejo de errores"""
    print(f"🚀 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completado")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error en {description}: {e}")
        print(f"Stderr: {e.stderr}")
        return False

def setup_project():
    """Configura el proyecto completo"""
    print("🌵 Iniciando deployment del Dashboard IoT Sonora...")
    
    # 1. Verificar Python
    if not run_command("python --version", "Verificar Python"):
        return False
    
    # 2. Instalar dependencias
    if not run_command("pip install -r requirements.txt", "Instalar dependencias"):
        return False
    
    # 3. Aplicar migraciones
    if not run_command("python manage.py makemigrations", "Crear migraciones"):
        return False
    
    if not run_command("python manage.py migrate", "Aplicar migraciones"):
        return False
    
    # 4. Crear superusuario
    print("👤 Creando superusuario...")
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dashboard_sonora.settings')
    django.setup()
    
    from django.contrib.auth.models import User
    if not User.objects.filter(username='admin').exists():
        User.objects.create_superuser('admin', 'admin@iotsonora.com', 'admin123')
        print("✅ Superusuario creado: admin/admin123")
    else:
        print("✅ Superusuario ya existe")
    
    # 5. Crear grupos de usuarios
    from django.contrib.auth.models import Group
    groups = ['Administradores', 'Usuarios Avanzados', 'Visitantes']
    for group_name in groups:
        Group.objects.get_or_create(name=group_name)
    print("✅ Grupos de usuarios creados")
    
    # 6. Colectar archivos estáticos
    if not run_command("python manage.py collectstatic --noinput", "Colectar archivos estáticos"):
        return False
    
    # 7. Crear directorios necesarios
    os.makedirs('logs', exist_ok=True)
    os.makedirs('backups', exist_ok=True)
    print("✅ Directorios creados")
    
    print("\n🎉 ¡Deployment completado exitosamente!")
    print("\n📋 Próximos pasos:")
    print("1. Ejecutar: python manage.py runserver")
    print("2. Ejecutar: python manage.py iniciar_mqtt")
    print("3. Acceder a: http://127.0.0.1:8000")
    print("4. Admin: http://127.0.0.1:8000/admin (admin/admin123)")
    print("5. API Docs: http://127.0.0.1:8000/swagger/")
    
    return True

if __name__ == "__main__":
    setup_project()