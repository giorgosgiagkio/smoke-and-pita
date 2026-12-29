from datetime import datetime, timedelta

from django import forms
from django.utils import timezone
from django.utils.translation import get_language, gettext_lazy as _

from products.models import Product
from reservations.models import Table

from reservations.services import (
    OPENING_TIME,
    LAST_RESERVATION_TIME,
    MAX_GUESTS,
)


# ===================================
# TABLE FORM
# ===================================

class TableForm(forms.ModelForm):

    capacity = forms.IntegerField(
        min_value=1,
        max_value=MAX_GUESTS,
        label='Seating Capacity',
        widget=forms.NumberInput(
            attrs={
                'class': 'dashboard-form-input',
                'min': 1,
                'max': MAX_GUESTS,
                'placeholder': 'Enter seating capacity',
            }
        )
    )

    class Meta:
        model = Table
        fields = ['table_number', 'capacity', 'is_active']
        labels = {
            'table_number': 'Table Number',
            'is_active': 'Active',
        }
        widgets = {
            'table_number': forms.NumberInput(
                attrs={
                    'class': 'dashboard-form-input',
                    'min': 1,
                    'placeholder': 'Enter table number',
                }
            ),
            'is_active': forms.CheckboxInput(
                attrs={'class': 'dashboard-form-checkbox'}
            ),
        }


# ===================================
# TABLE AVAILABILITY FORM
# ===================================

class TableAvailabilityForm(forms.Form):

    date = forms.DateField(
        label='Select Date',
        widget=forms.DateInput(
            attrs={'type': 'date', 'class': 'dashboard-form-input'}
        )
    )

    time = forms.ChoiceField(
        label='Select Time',
        choices=[],
        widget=forms.Select(attrs={'class': 'dashboard-form-input'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        time_choices = []
        current = datetime.combine(
            timezone.localdate(), OPENING_TIME
        )
        last = datetime.combine(
            timezone.localdate(), LAST_RESERVATION_TIME
        )

        while current <= last:
            time_value = current.strftime('%H:%M')
            time_choices.append((time_value, time_value))
            current += timedelta(minutes=30)

        self.fields['time'].choices = time_choices
        self.fields['date'].widget.attrs['min'] = (
            timezone.localdate().isoformat()
        )

    def clean_date(self):
        selected_date = self.cleaned_data['date']

        if selected_date < timezone.localdate():
            raise forms.ValidationError(
                'Please select today or a future date.'
            )

        return selected_date

    def clean(self):
        cleaned_data = super().clean()
        selected_date = cleaned_data.get('date')
        selected_time = cleaned_data.get('time')

        if selected_date and selected_time:
            parsed_time = datetime.strptime(
                selected_time, '%H:%M'
            ).time()
            start_time = timezone.make_aware(
                datetime.combine(selected_date, parsed_time)
            )
            cleaned_data['start_time'] = start_time

        return cleaned_data


# ===================================
# TABLE SCHEDULE FORM
# ===================================

class TableScheduleForm(forms.Form):

    date = forms.DateField(
        label='Select Date',
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date', 'class': 'dashboard-form-input'}
        )
    )


# ===================================
# PRODUCT MANAGEMENT FORM
# ===================================

class ProductForm(forms.ModelForm):

    MAX_IMAGE_SIZE = 5 * 1024 * 1024

    ALLOWED_IMAGE_FORMATS = {
        'JPEG',
        'PNG',
        'WEBP',
    }

    source_language = forms.ChoiceField(
        label=_('Language of the original text'),
        choices=(
            ('en', _('English')),
            ('el', _('Greek')),
        ),
        required=False,
        widget=forms.Select(
            attrs={'class': 'dashboard-form-input'}
        )
    )

    translated_name = forms.CharField(
        label=_('Product name in the other language'),
        required=False,
        max_length=150,
        widget=forms.TextInput(
            attrs={
                'class': 'dashboard-form-input',
                'maxlength': 150,
                'placeholder': _('Leave empty for automatic translation'),
            }
        )
    )

    translated_description = forms.CharField(
        label=_('Description in the other language'),
        required=False,
        widget=forms.Textarea(
            attrs={
                'class': 'dashboard-form-input',
                'rows': 5,
                'placeholder': _('Leave empty for automatic translation'),
            }
        )
    )

    class Meta:

        model = Product

        fields = [
            'name',
            'category',
            'description',
            'price',
            'image',
            'available',
        ]

        labels = {
            'name': _('Product Name'),
            'category': _('Category'),
            'description': _('Description'),
            'price': _('Regular Price (€)'),
            'image': _('Product Image'),
            'available': _('Available for ordering'),
        }

        widgets = {

            'name': forms.TextInput(
                attrs={
                    'class': 'dashboard-form-input',
                    'placeholder': _('Enter product name'),
                    'maxlength': 150,
                }
            ),

            'category': forms.Select(
                attrs={
                    'class': 'dashboard-form-input',
                }
            ),

            'description': forms.Textarea(
                attrs={
                    'class': 'dashboard-form-input',
                    'placeholder': _('Enter product description'),
                    'rows': 5,
                }
            ),

            'price': forms.NumberInput(
                attrs={
                    'class': 'dashboard-form-input',
                    'placeholder': '0.00',
                    'min': '0.01',
                    'step': '0.01',
                }
            ),

            'image': forms.ClearableFileInput(
                attrs={
                    'class': 'dashboard-form-input',
                    'accept': 'image/jpeg,image/png,image/webp',
                }
            ),

            'available': forms.CheckboxInput(
                attrs={
                    'class': 'dashboard-form-checkbox',
                }
            ),

        }

        help_texts = {
            'image': _('JPG, PNG or WEBP. Maximum size: 5 MB.'),
            'available': _(
                'Unavailable products will not appear '
                'in the customer menu.'
            ),
        }

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        active = (get_language() or 'en').lower()
        self.source_language = 'el' if active.startswith('el') else 'en'
        self.initial['source_language'] = self.source_language

        if self.instance.pk:
            # The primary edit fields correspond to the current site language.
            self.fields['source_language'].disabled = True
            target = 'en' if self.source_language == 'el' else 'el'

            self.initial['translated_name'] = (
                getattr(self.instance, f'name_{target}') or ''
            )
            self.initial['translated_description'] = (
                getattr(self.instance, f'description_{target}') or ''
            )

    def clean_source_language(self):
        return self.cleaned_data.get('source_language') or self.source_language

    def get_translation_input(self, *, creating):
        # Keep the original API field names and all existing model-form checks.
        data = {
            field: self.cleaned_data[field]
            for field in self.Meta.fields
            if field in self.cleaned_data
            and (creating or field in self.changed_data)
        }

        manual = {}

        for field in ('name', 'description'):
            other_field = f'translated_{field}'

            # Old clients/tests that do not send the optional fields must not
            # clear or regenerate translations during unrelated updates.
            if self.add_prefix(other_field) not in self.data:
                continue

            if creating or other_field in self.changed_data:
                value = self.cleaned_data.get(other_field, '').strip()
                if value or not creating:
                    manual[field] = value

        return data, self.cleaned_data['source_language'], manual

    # ===================================
    # PRODUCT NAME VALIDATION
    # ===================================

    def clean_name(self):

        name = self.cleaned_data['name'].strip()

        if not name:

            raise forms.ValidationError(
                _('Product name is required.')
            )

        return name

    # ===================================
    # DESCRIPTION VALIDATION
    # ===================================

    def clean_description(self):

        description = self.cleaned_data['description'].strip()

        if not description:

            raise forms.ValidationError(
                _('Product description is required.')
            )

        return description

    # ===================================
    # PRICE VALIDATION
    # ===================================

    def clean_price(self):

        price = self.cleaned_data['price']

        if (
            self.instance.pk
            and self.instance.is_on_offer
        ):

            offer_price = self.instance.offer_price

            if offer_price is None:

                raise forms.ValidationError(
                    _('This product has an invalid active offer. '
                      'Please correct or disable the offer first.')
                )

            if price <= offer_price:

                raise forms.ValidationError(
                    _('The regular price must be higher '
                      'than the active offer price.')
                )

        return price

    # ===================================
    # IMAGE VALIDATION
    # ===================================

    def clean_image(self):

        image = self.cleaned_data.get('image')

        uploaded_image = self.files.get(
            self.add_prefix('image')
        )

        if uploaded_image is None:

            return image

        if uploaded_image.size > self.MAX_IMAGE_SIZE:

            raise forms.ValidationError(
                _('The image must not exceed 5 MB.')
            )

        image_format = getattr(
            getattr(image, 'image', None),
            'format',
            None
        )

        if image_format not in self.ALLOWED_IMAGE_FORMATS:

            raise forms.ValidationError(
                _('Only JPG, PNG and WEBP images are allowed.')
            )

        return image

    # ===================================
    # EXISTING OFFER VALIDATION
    # ===================================

    def clean(self):

        cleaned_data = super().clean()

        if self.instance.pk and self.instance.is_on_offer:

            if self.instance.offer_price is None:

                if 'price' not in self.errors:

                    self.add_error(
                        'price',
                        _('Please correct or disable '
                          'the existing offer first.')
                    )

        return cleaned_data
