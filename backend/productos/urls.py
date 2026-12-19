from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    CategoriaViewSet,
    CurrentUserView,
    LoginView,
    LogoutView,
    ProductoViewSet,
    RegisterView,
)

router = DefaultRouter()
router.register('categorias', CategoriaViewSet, basename='categoria')
router.register('productos', ProductoViewSet, basename='producto')

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='auth-register'),
    path('auth/login/', LoginView.as_view(), name='auth-login'),
    path('auth/me/', CurrentUserView.as_view(), name='auth-current-user'),
    path('auth/logout/', LogoutView.as_view(), name='auth-logout'),
    *router.urls,
]
