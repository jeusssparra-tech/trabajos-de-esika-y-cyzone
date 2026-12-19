"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from productos.views import (
    health_check,
    proveedor_create,
    proveedor_delete,
    proveedor_list,
    proveedor_update,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='health-check'),
    path('api/', include('productos.urls')),

    # Vistas HTML con formularios (CRUD clasico, sin pasar por la API)
    path('proveedores/', proveedor_list, name='proveedor_list'),
    path('proveedores/nuevo/', proveedor_create, name='proveedor_create'),
    path('proveedores/<int:pk>/editar/', proveedor_update, name='proveedor_update'),
    path('proveedores/<int:pk>/eliminar/', proveedor_delete, name='proveedor_delete'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
