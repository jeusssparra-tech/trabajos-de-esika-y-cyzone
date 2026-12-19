from django.contrib.auth import authenticate, get_user_model
from django.db.models import Q
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Categoria, Producto

User = get_user_model()


class CategoriaSerializer(serializers.ModelSerializer):
    def validate_nombre(self, value):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            categories = Categoria.objects.filter(
                Q(owner=request.user) | Q(owner__isnull=True),
                nombre__iexact=value,
            )
            if self.instance:
                categories = categories.exclude(pk=self.instance.pk)
            if categories.exists():
                raise serializers.ValidationError('Ya tienes una categoría con ese nombre.')
        return value

    class Meta:
        model = Categoria
        fields = ['id', 'nombre']


class ProductoSerializer(serializers.ModelSerializer):
    categoria_nombre = serializers.CharField(source='categoria.nombre', read_only=True)
    total = serializers.SerializerMethodField()
    editable = serializers.SerializerMethodField()
    es_catalogo = serializers.SerializerMethodField()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            categories = Categoria.objects.filter(Q(owner=request.user) | Q(owner__isnull=True))
            if request.user.is_superuser:
                categories = Categoria.objects.all()
            self.fields['categoria'].queryset = categories

    def get_total(self, producto):
        return f'{producto.precio * producto.stock:.2f}'

    def get_editable(self, producto):
        request = self.context.get('request')
        return bool(
            request
            and request.user.is_authenticated
            and (request.user.is_superuser or producto.owner_id == request.user.pk)
        )

    def get_es_catalogo(self, producto):
        request = self.context.get('request')
        return bool(
            producto.visible_para_clientes
            and request
            and request.user.is_authenticated
            and producto.owner_id != request.user.pk
        )

    class Meta:
        model = Producto
        fields = [
            'id', 'nombre', 'descripcion', 'precio', 'stock',
            'categoria', 'categoria_nombre', 'imagen', 'activo',
            'visible_para_clientes', 'editable', 'es_catalogo', 'total',
            'creado_en', 'actualizado_en',
        ]
        read_only_fields = ['visible_para_clientes', 'editable', 'es_catalogo', 'total']


class RegisterSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(max_length=150, allow_blank=False)
    password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    password_confirm = serializers.CharField(write_only=True, style={'input_type': 'password'})
    email = serializers.EmailField()

    class Meta:
        model = User
        fields = ['id', 'first_name', 'username', 'email', 'password', 'password_confirm']
        read_only_fields = ['id']

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Ya existe una cuenta con ese correo electrónico.')
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Las contraseñas no coinciden.'})

        user = User(
            first_name=attrs.get('first_name'),
            username=attrs.get('username'),
            email=attrs.get('email'),
        )
        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': list(error.messages)}) from error
        return attrs

    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        return User.objects.create_user(password=password, **validated_data)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        identifier = attrs['username'].strip()
        password = attrs['password']
        request = self.context.get('request')
        user = authenticate(request=request, username=identifier, password=password)

        if user is None and '@' in identifier:
            matches = User.objects.filter(email__iexact=identifier)
            if matches.count() == 1:
                candidate = matches.first()
                if candidate.check_password(password) and candidate.is_active:
                    user = candidate

        if user is None:
            raise serializers.ValidationError(
                'No se encontró una cuenta con esos datos. Revisa tu usuario o correo y contraseña, o crea una cuenta.'
            )
        attrs['user'] = user
        return attrs
