from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import viewsets, filters, status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.permissions import (
    AllowAny,
    BasePermission,
    IsAuthenticated,
    SAFE_METHODS,
)
from rest_framework.views import APIView
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.shortcuts import get_object_or_404, redirect, render
from .forms import ProveedorForm
from .models import Categoria, Producto, Proveedor

from .serializers import (
    CategoriaSerializer,
    LoginSerializer,
    ProductoSerializer,
    RegisterSerializer,
)

class IsOwnerOrSuperuser(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.is_superuser or obj.owner_id == request.user.pk


class IsProductOwnerOrPublishedReadOnly(IsOwnerOrSuperuser):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        return super().has_object_permission(request, view, obj)


class CategoriaViewSet(viewsets.ModelViewSet):
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrSuperuser]

    def get_queryset(self):
        if self.request.user.is_superuser:
            return Categoria.objects.all()
        return Categoria.objects.filter(
            Q(owner=self.request.user) | Q(owner__isnull=True)
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ProductoViewSet(viewsets.ModelViewSet):
    serializer_class = ProductoSerializer
    permission_classes = [IsAuthenticated, IsProductOwnerOrPublishedReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['categoria', 'activo']
    search_fields = ['nombre', 'descripcion']

    def get_queryset(self):
        products = Producto.objects.select_related('categoria')
        if self.request.user.is_superuser:
            return products
        return products.filter(
            Q(owner=self.request.user)
            | Q(visible_para_clientes=True, activo=True)
        )

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token = Token.objects.create(user=user)
        return Response({
            'token': token.key,
            'user': {
                'id': user.pk,
                'first_name': user.first_name,
                'username': user.get_username(),
                'email': user.email,
                'is_superuser': user.is_superuser,
            },
        }, status=status.HTTP_201_CREATED)


class LoginView(ObtainAuthToken):
    permission_classes = [AllowAny]
    authentication_classes = []
    serializer_class = LoginSerializer


class CurrentUserView(APIView):
    def get(self, request):
        return Response({
            'id': request.user.pk,
            'first_name': request.user.first_name,
            'username': request.user.get_username(),
            'email': request.user.email,
            'is_superuser': request.user.is_superuser,
        })


class LogoutView(APIView):
    def post(self, request):
        request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    """Endpoint simple para verificar que la API esta funcionando."""
    return Response({'status': 'ok', 'app': 'inventario-esika-backend'})

def proveedor_list(request):
    proveedores = Proveedor.objects.all()
    return render(request, 'productos/proveedor_list.html', {'proveedores': proveedores})

def proveedor_create(request):
    if request.method == 'POST':
        form = ProveedorForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('proveedor_list')
    else:
        form = ProveedorForm()
    return render(request, 'productos/proveedor_form.html', {'form': form})

def proveedor_update(request, pk):
    proveedor = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            form.save()
            return redirect('proveedor_list')
    else:
        form = ProveedorForm(instance=proveedor)
    return render(request, 'productos/proveedor_form.html', {'form': form})

def proveedor_delete(request, pk):
    proveedor = get_object_or_404(Proveedor, pk=pk)
    if request.method == 'POST':
        proveedor.delete()
        return redirect('proveedor_list')
    return render(request, 'productos/proveedor_confirm_delete.html', {'proveedor': proveedor})
