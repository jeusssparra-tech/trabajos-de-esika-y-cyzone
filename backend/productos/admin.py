from django.contrib import admin

from .models import Categoria, Producto

admin.site.site_header = 'Inventario de ESIKA'
admin.site.site_title = 'Inventario de ESIKA'
admin.site.index_title = 'Administración de inventario'


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('id', 'nombre', 'owner')
    search_fields = ('nombre',)


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'nombre',
        'owner',
        'categoria',
        'precio',
        'stock',
        'activo',
        'visible_para_clientes',
    )
    list_filter = ('owner', 'categoria', 'activo', 'visible_para_clientes')
    search_fields = ('nombre', 'descripcion', 'owner__username')
    actions = ('publicar_para_clientes', 'ocultar_a_clientes')

    @admin.action(description='Publicar productos seleccionados para clientes')
    def publicar_para_clientes(self, request, queryset):
        queryset.update(visible_para_clientes=True)

    @admin.action(description='Ocultar productos seleccionados a clientes')
    def ocultar_a_clientes(self, request, queryset):
        queryset.update(visible_para_clientes=False)
