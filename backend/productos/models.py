from django.db import models
from django.conf import settings


class Categoria(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='inventory_categories',
        null=True,
        blank=True,
        verbose_name='Propietario',
        help_text='Déjalo vacío para una categoría compartida con todos los clientes.',
    )
    nombre = models.CharField(max_length=100)

    class Meta:
        verbose_name = 'Categoria'
        verbose_name_plural = 'Categorias'
        ordering = ['nombre']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'nombre'], name='unique_category_per_owner'),
        ]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='inventory_products',
        null=True,
        blank=True,
        verbose_name='Propietario',
        help_text='Déjalo vacío para un producto compartido del catálogo ESIKA.',
    )
    nombre = models.CharField(max_length=150)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    categoria = models.ForeignKey(
        Categoria, on_delete=models.SET_NULL, null=True, blank=True, related_name='productos'
    )
    imagen = models.ImageField(upload_to='productos/', null=True, blank=True)
    visible_para_clientes = models.BooleanField(
        default=False,
        verbose_name='Visible para clientes',
        help_text='Permite que los clientes vean el producto sin poder modificarlo.',
    )
    activo = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-creado_en']

    def __str__(self):
        return self.nombre


class Proveedor(models.Model):
    nombre = models.CharField(max_length=150)
    telefono = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    activo = models.BooleanField(default=True)


    class Meta:
        verbose_name =  'Proveedor'
        verbose_name_plural =  'Proveedores'
        ordering = ['nombre']


        def __str__(self):
         return self.nombre