from django.core.management.base import BaseCommand, CommandError

from products.models import Product
from foodspot.translation_service import (
    translate_text,
    TranslationServiceError,
)


class Command(BaseCommand):

    help = 'Automatically translate missing product translations.'

    def add_arguments(self, parser):

        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Preview translations without saving them.'
        )

    def handle(self, *args, **options):

        dry_run = options['dry_run']

        translated_count = 0
        failed_count = 0

        for product in Product.objects.order_by('pk'):

            updates = {}

            try:

                for field in ('name', 'description'):

                    english = getattr(product, f'{field}_en')
                    greek = getattr(product, f'{field}_el')

                    if english and not greek:

                        target_field = f'{field}_el'

                        translated = translate_text(
                            english, 'en', 'el'
                        )

                    elif greek and not english:

                        target_field = f'{field}_en'

                        translated = translate_text(
                            greek, 'el', 'en'
                        )

                    else:
                        continue

                    max_length = Product._meta.get_field(
                        target_field
                    ).max_length

                    if not translated.strip():
                        raise TranslationServiceError(
                            'Empty translation.'
                        )

                    if max_length and len(translated) > max_length:
                        raise TranslationServiceError(
                            'Translation exceeds the field limit.'
                        )

                    updates[target_field] = translated

                if updates:

                    if not dry_run:

                        Product.objects.filter(
                            pk=product.pk
                        ).update(**updates)

                    translated_count += 1

                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Product {product.pk}: {updates}'
                        )
                    )

            except TranslationServiceError as exc:

                failed_count += 1

                self.stderr.write(
                    f'Product {product.pk}: {exc}'
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Products translated: {translated_count}'
            )
        )

        if dry_run:
            self.stdout.write('Preview only. No changes saved.')

        if failed_count:
            raise CommandError(
                f'Failed products: {failed_count}'
            )