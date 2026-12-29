from decimal import Decimal
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase
from django.utils.translation import override
from django.core.exceptions import ValidationError

from dashboard.forms import ProductForm
from dashboard.services import (
    prepare_product_translations,
    create_product,
    update_product,
)

from foodspot.translation_service import TranslationServiceError
from products.models import Product


class ProductTranslationTests(SimpleTestCase):

    @patch('dashboard.services.translate_text')
    def test_english_to_greek(self, mock_translate):

        mock_translate.return_value = 'Σουβλάκι'

        data, missing = prepare_product_translations(
            {'name': 'Souvlaki'},
            source_language='en'
        )

        self.assertEqual(data['name_en'], 'Souvlaki')
        self.assertEqual(data['name_el'], 'Σουβλάκι')
        self.assertEqual(missing, [])

    @patch('dashboard.services.translate_text')
    def test_greek_to_english(self, mock_translate):

        mock_translate.return_value = 'Greek Salad'

        data, missing = prepare_product_translations(
            {'name': 'Χωριάτικη σαλάτα'},
            source_language='el'
        )

        self.assertEqual(data['name_en'], 'Greek Salad')
        self.assertEqual(data['name_el'], 'Χωριάτικη σαλάτα')
        self.assertEqual(missing, [])

    @patch('dashboard.services.translate_text')
    def test_manual_translation(self, mock_translate):

        data, missing = prepare_product_translations(
            {'name': 'Souvlaki'},
            source_language='en',
            manual_translations={
                'name': 'Χειροποίητο σουβλάκι'
            }
        )

        self.assertEqual(
            data['name_el'],
            'Χειροποίητο σουβλάκι'
        )

        mock_translate.assert_not_called()

    @patch('dashboard.services.translate_text')
    def test_price_change_does_not_translate(self, mock_translate):

        data, missing = prepare_product_translations(
            {'price': Decimal('5.00')},
            source_language='en'
        )

        self.assertEqual(data['price'], Decimal('5.00'))

        mock_translate.assert_not_called()

    @patch('dashboard.services.translate_text')
    def test_translation_service_unavailable(self, mock_translate):

        mock_translate.side_effect = TranslationServiceError(
            'Service unavailable'
        )

        data, missing = prepare_product_translations(
            {'name': 'Souvlaki'},
            source_language='en'
        )

        self.assertEqual(data['name_en'], 'Souvlaki')
        self.assertIsNone(data['name_el'])
        self.assertIn('name', missing)

    def test_invalid_language(self):

        with self.assertRaises(ValidationError):

            prepare_product_translations(
                {'name': 'Souvlaki'},
                source_language='invalid'
            )

    @patch('dashboard.services.translate_text')
    def test_translation_length_validation(self, mock_translate):

        mock_translate.return_value = 'a' * 151

        data, missing = prepare_product_translations(
            {'name': 'Souvlaki'},
            source_language='en'
        )

        self.assertIsNone(data['name_el'])
        self.assertIn('name', missing)


class ProductTranslationIntegrationTests(TestCase):

    def setUp(self):

        with override('en'):

            self.product = create_product(
                name_en='Chicken Souvlaki',
                name_el='Σουβλάκι κοτόπουλο',
                description_en='Grilled chicken',
                description_el='Ψητό κοτόπουλο',
                category='skewers',
                price=Decimal('3.50'),
                available=True
            )

    def test_english_display(self):

        with override('en'):

            self.assertEqual(
                self.product.name,
                'Chicken Souvlaki'
            )

    def test_greek_display(self):

        with override('el'):

            self.assertEqual(
                self.product.name,
                'Σουβλάκι κοτόπουλο'
            )

    def test_price_update_preserves_translations(self):

        update_product(
            product_id=self.product.pk,
            price=Decimal('4.00')
        )

        self.product.refresh_from_db()

        self.assertEqual(self.product.price, Decimal('4.00'))
        self.assertEqual(self.product.name_en, 'Chicken Souvlaki')
        self.assertEqual(self.product.name_el, 'Σουβλάκι κοτόπουλο')

    def test_invalid_product_fields(self):

        with self.assertRaises(ValidationError):

            update_product(
                product_id=self.product.pk,
                invalid_field='Invalid'
            )

    def test_product_form_source_language(self):

        with override('en'):

            form = ProductForm(data={
                'name': 'Χωριάτικη σαλάτα',
                'description': 'Ντομάτα και αγγούρι',
                'category': 'salads',
                'price': '5.00',
                'source_language': 'el',
            })

            self.assertTrue(
                form.is_valid(),
                form.errors.as_text()
            )

            data, language, manual = form.get_translation_input(
                creating=True
            )

            self.assertEqual(language, 'el')
            self.assertEqual(data['name'], 'Χωριάτικη σαλάτα')