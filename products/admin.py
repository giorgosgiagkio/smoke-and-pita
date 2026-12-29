from django import forms
from django.contrib import admin, messages
from django.utils.translation import gettext_lazy as _

from modeltranslation.admin import TranslationAdmin

from .models import Product

from foodspot.translation_service import (
    translate_text,
    TranslationServiceError,
)


class ProductAdminForm(forms.ModelForm):

    name_en = forms.CharField(
        label=_('Product Name (English)'),
        max_length=150,
        required=False
    )

    name_el = forms.CharField(
        label=_('Product Name (Greek)'),
        max_length=150,
        required=False
    )

    description_en = forms.CharField(
        label=_('Description (English)'),
        widget=forms.Textarea,
        required=False
    )

    description_el = forms.CharField(
        label=_('Description (Greek)'),
        widget=forms.Textarea,
        required=False
    )

    class Meta:

        model = Product

        fields = (
            'name_en',
            'name_el',
            'category',
            'description_en',
            'description_el',
            'price',
            'is_on_offer',
            'offer_price',
            'image',
            'available',
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.translation_missing = []

    def clean(self):

        cleaned_data = super().clean()

        if self.errors:
            return cleaned_data

        # Validate that at least one language exists.

        for field in ('name', 'description'):

            english = cleaned_data.get(f'{field}_en')
            greek = cleaned_data.get(f'{field}_el')

            if not english and not greek:

                self.add_error(
                    f'{field}_en',
                    _('Enter the text in at least one language.')
                )

        if self.errors:
            return cleaned_data

        # Automatically fill missing translations.

        for field in ('name', 'description'):

            en_field = f'{field}_en'
            el_field = f'{field}_el'

            english = cleaned_data.get(en_field)
            greek = cleaned_data.get(el_field)

            # Preserve existing manual translations.

            if english and greek:
                continue

            if (
                self.instance.pk
                and en_field not in self.changed_data
                and el_field not in self.changed_data
            ):
                continue

            if english:

                source_text = english
                source_language = 'en'
                target_language = 'el'
                target_field = el_field

            else:

                source_text = greek
                source_language = 'el'
                target_language = 'en'
                target_field = en_field

            try:

                translated = translate_text(
                    source_text,
                    source_language,
                    target_language
                ).strip()

                max_length = Product._meta.get_field(
                    target_field
                ).max_length

                if not translated:

                    raise TranslationServiceError(
                        'Empty translation.'
                    )

                if max_length and len(translated) > max_length:

                    raise TranslationServiceError(
                        'Translation is too long.'
                    )

                cleaned_data[target_field] = translated

            except TranslationServiceError:

                cleaned_data[target_field] = None

                self.translation_missing.append(field)

        return cleaned_data


@admin.register(Product)
class ProductAdmin(TranslationAdmin):

    form = ProductAdminForm

    list_display = (
        'name',
        'category',
        'price',
        'is_on_offer',
        'offer_price',
        'available',
    )

    list_filter = (
        'category',
        'is_on_offer',
        'available',
    )

    search_fields = (
        'name',
        'name_en',
        'name_el',
    )

    def save_model(self, request, obj, form, change):

        super().save_model(
            request,
            obj,
            form,
            change
        )

        if form.translation_missing:

            self.message_user(
                request,
                _('Some translations could not be generated. '
                  'The original text was saved.'),
                level=messages.WARNING
            )