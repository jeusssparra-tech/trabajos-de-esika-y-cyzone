from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Categoria, Producto

User = get_user_model()


class InventoryAccountTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            username='inventario-a',
            email='a@example.test',
            password='SecurePass!2345',
        )
        self.other_user = User.objects.create_user(
            username='inventario-b',
            email='b@example.test',
            password='SecurePass!2345',
        )
        self.owner_category = Categoria.objects.create(owner=self.owner, nombre='Maquillaje')
        self.other_category = Categoria.objects.create(owner=self.other_user, nombre='Cuidado')
        self.product = Producto.objects.create(
            owner=self.owner,
            nombre='Labial',
            precio='12.50',
            stock=4,
            categoria=self.owner_category,
        )
        self.client.force_authenticate(user=self.owner)

    def test_inventory_lists_only_the_current_users_products_and_categories(self):
        Producto.objects.create(
            owner=self.other_user,
            nombre='Crema',
            precio='20.00',
            stock=3,
            categoria=self.other_category,
        )

        product_response = self.client.get('/api/productos/')
        category_response = self.client.get('/api/categorias/')

        self.assertEqual(product_response.status_code, status.HTTP_200_OK)
        self.assertEqual([item['nombre'] for item in product_response.data], ['Labial'])
        self.assertEqual(product_response.data[0]['total'], '50.00')
        self.assertEqual([item['nombre'] for item in category_response.data], ['Maquillaje'])

    def test_user_cannot_assign_another_users_category(self):
        response = self.client.post('/api/productos/', {
            'nombre': 'Producto ajeno',
            'precio': '5.00',
            'stock': 1,
            'categoria': self.other_category.pk,
            'activo': True,
        })

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Producto.objects.filter(nombre='Producto ajeno').exists())

    def test_user_cannot_read_another_users_product(self):
        other_product = Producto.objects.create(
            owner=self.other_user,
            nombre='Crema',
            precio='20.00',
            stock=3,
        )

        response = self.client.get(f'/api/productos/{other_product.pk}/')

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_updating_stock_updates_product_total(self):
        response = self.client.patch(
            f'/api/productos/{self.product.pk}/',
            {'stock': 6},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], '75.00')

    def test_customers_can_see_published_products_but_cannot_change_them(self):
        published = Producto.objects.create(
            owner=self.other_user,
            nombre='Producto publicado',
            precio='30.00',
            stock=2,
            activo=True,
            visible_para_clientes=True,
        )
        Producto.objects.create(
            owner=self.other_user,
            nombre='Producto privado',
            precio='15.00',
            stock=1,
        )
        Producto.objects.create(
            owner=self.other_user,
            nombre='Producto inactivo',
            precio='18.00',
            stock=1,
            activo=False,
            visible_para_clientes=True,
        )

        listing = self.client.get('/api/productos/')
        published_data = next(item for item in listing.data if item['id'] == published.pk)
        update = self.client.patch(f'/api/productos/{published.pk}/', {'stock': 99})

        self.assertIn('Producto publicado', [item['nombre'] for item in listing.data])
        self.assertNotIn('Producto privado', [item['nombre'] for item in listing.data])
        self.assertNotIn('Producto inactivo', [item['nombre'] for item in listing.data])
        self.assertFalse(published_data['editable'])
        self.assertTrue(published_data['es_catalogo'])
        self.assertEqual(update.status_code, status.HTTP_403_FORBIDDEN)
        published.refresh_from_db()
        self.assertEqual(published.stock, 2)

    def test_customers_cannot_publish_their_own_products(self):
        response = self.client.post('/api/productos/', {
            'nombre': 'Producto propio',
            'precio': '5.00',
            'stock': 1,
            'visible_para_clientes': True,
            'activo': True,
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        product = Producto.objects.get(pk=response.data['id'])
        self.assertEqual(product.owner, self.owner)
        self.assertFalse(product.visible_para_clientes)

    def test_superuser_can_manage_products_across_accounts(self):
        private_product = Producto.objects.create(
            owner=self.other_user,
            nombre='Producto de otra cuenta',
            precio='15.00',
            stock=2,
        )
        superuser = User.objects.create_superuser(
            username='administrador',
            email='admin@example.test',
            password='SecurePass!2345',
        )
        self.client.force_authenticate(user=superuser)

        listing = self.client.get('/api/productos/')
        update = self.client.patch(
            f'/api/productos/{private_product.pk}/',
            {'stock': 7},
        )

        self.assertIn(
            'Producto de otra cuenta',
            [item['nombre'] for item in listing.data],
        )
        self.assertEqual(update.status_code, status.HTTP_200_OK)
        private_product.refresh_from_db()
        self.assertEqual(private_product.stock, 7)

    def test_product_api_requires_authentication(self):
        anonymous_client = APIClient()

        response = anonymous_client.get('/api/productos/')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class RegistrationTests(APITestCase):
    def test_registration_creates_a_user_and_returns_an_access_token(self):
        response = self.client.post('/api/auth/register/', {
            'first_name': 'Ana Pérez',
            'username': 'nueva-cuenta',
            'email': 'nueva@example.test',
            'password': 'UniqueStrongPass!298',
            'password_confirm': 'UniqueStrongPass!298',
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='nueva-cuenta')
        self.assertEqual(user.first_name, 'Ana Pérez')
        self.assertTrue(user.check_password('UniqueStrongPass!298'))
        self.assertTrue(response.data['token'])
        self.assertEqual(response.data['user']['first_name'], 'Ana Pérez')

        self.client.credentials(HTTP_AUTHORIZATION=f'Token {response.data["token"]}')
        profile = self.client.get('/api/auth/me/')
        self.assertEqual(profile.data['first_name'], 'Ana Pérez')

    def test_login_returns_a_token_and_logout_invalidates_it(self):
        user = User.objects.create_user(
            username='cuenta-existente',
            email='existente@example.test',
            password='SecurePass!2345',
        )
        login = self.client.post('/api/auth/login/', {
            'username': 'cuenta-existente',
            'password': 'SecurePass!2345',
        })

        self.assertEqual(login.status_code, status.HTTP_200_OK)
        self.assertTrue(Token.objects.filter(user=user, key=login.data['token']).exists())

        self.client.credentials(HTTP_AUTHORIZATION=f'Token {login.data["token"]}')
        logout = self.client.post('/api/auth/logout/')

        self.assertEqual(logout.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(user=user).exists())

    def test_login_accepts_email_address(self):
        user = User.objects.create_user(
            username='cuenta-correo',
            email='correo@example.test',
            password='SecurePass!2345',
        )

        response = self.client.post('/api/auth/login/', {
            'username': 'CORREO@example.test',
            'password': 'SecurePass!2345',
        })

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(Token.objects.filter(user=user, key=response.data['token']).exists())

    def test_invalid_login_returns_a_clear_spanish_message(self):
        response = self.client.post('/api/auth/login/', {
            'username': 'no-existe',
            'password': 'WrongPassword!234',
        })

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('correo', str(response.data).lower())

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post('/api/auth/register/', {
            'first_name': 'Ana Pérez',
            'username': 'nueva-cuenta',
            'email': 'nueva@example.test',
            'password': 'UniqueStrongPass!298',
            'password_confirm': 'DifferentStrongPass!298',
        })

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username='nueva-cuenta').exists())
