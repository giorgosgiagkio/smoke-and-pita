import json
from pathlib import Path

import polib

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):

    help = 'Apply reviewed Greek translations to the existing Django catalog.'

    def handle(self, *args, **options):

        translations_path = Path(__file__).with_name(
            'template_translations_el.json'
        )

        with translations_path.open(encoding='utf-8') as file:
            translations = json.load(file)

        ignore_args = [
            '--ignore=.venv/*',
            '--ignore=media/*',
            '--ignore=staticfiles/*',
            '--ignore=node_modules/*',
        ]

        self.stdout.write('Extracting translatable application strings...')

        call_command(
            'makemessages',
            '-l', 'el',
            *ignore_args
        )

        po_path = (
            settings.BASE_DIR
            / 'locale'
            / 'el'
            / 'LC_MESSAGES'
            / 'django.po'
        )

        if not po_path.is_file():
            raise CommandError('Greek Django translation catalog was not found.')

        po = polib.pofile(str(po_path))

        matched = 0
        updated = 0

        for entry in po:

            if entry.obsolete or entry.msgid_plural or entry.msgctxt:
                continue

            source = entry.msgid

            # blocktrans sometimes includes whitespace from the template.
            key = ' '.join(source.split())

            if source in translations:
                translation = translations[source]
            elif key in translations:
                translation = translations[key]
            else:
                continue

            matched += 1

            leading = source[:len(source) - len(source.lstrip())]
            trailing = source[len(source.rstrip()):]

            translation = (
                leading + translation.strip() + trailing
            )

            if entry.msgstr != translation or 'fuzzy' in entry.flags:

                entry.msgstr = translation

                if 'fuzzy' in entry.flags:
                    entry.flags.remove('fuzzy')

                updated += 1

        # Preserve every catalog entry outside the reviewed translation map.
        po.save()

        self.stdout.write('Compiling the Greek translation catalog...')

        call_command(
            'compilemessages',
            '-l', 'el',
            *ignore_args
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Reviewed matches: {matched}. Updated messages: {updated}.'
            )
        )
