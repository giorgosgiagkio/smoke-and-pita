from unittest.mock import patch

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from products.models import Product
from foodspot.translation_service import TranslationServiceError


class AdminTranslationTests(TestCase):

    def setUp(self):

        self.admin = get_user_model().objects.create_superuser(
            username='testadmin',
            email='admin@example.com',
            password='TestPassword123!'
        )

        self.client.force_login(self.admin)

        self.url = reverse('admin:products_product_add')

        self.data = {
            'name_en': '',
            'name_el': 'Σουβλάκι',
            'description_en': '',
            'description_el': 'Ψητό κρέας',
            'category': 'skewers',
            'price': '3.50',
            'offer_price': '',
            '_save': 'Save',
        }

    @patch('products.admin.translate_text')
    def test_create_product_from_greek(self, mock_translate):

        mock_translate.side_effect = [
            'Souvlaki',
            'Grilled meat',
        ]

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 302)

        product = Product.objects.get(name_el='Σουβλάκι')

        self.assertEqual(product.name_en, 'Souvlaki')
        self.assertEqual(
            product.description_en,
            'Grilled meat'
        )

    @patch('products.admin.translate_text')
    def test_preserve_manual_translations(self, mock_translate):

        self.data['name_en'] = 'Souvlaki'
        self.data['description_en'] = 'Grilled meat'

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 302)

        mock_translate.assert_not_called()

    @patch('products.admin.translate_text')
    def test_translation_service_unavailable(self, mock_translate):

        mock_translate.side_effect = TranslationServiceError(
            'Service unavailable'
        )

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Product.objects.filter(name_el='Σουβλάκι').exists()
        )

    @patch('products.admin.translate_text')
    def test_empty_product_name(self, mock_translate):

        self.data['name_en'] = ''
        self.data['name_el'] = ''

        response = self.client.post(self.url, self.data)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Product.objects.count(), 0)