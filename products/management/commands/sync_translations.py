import re
import polib

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand

from foodspot.translation_service import (
    translate_text,
    TranslationServiceError,
)


class Command(BaseCommand):

    help = 'Automatically synchronize application translations.'

    # ===================================
    # PROTECTED TOKENS
    # ===================================

    TOKEN_PATTERN = re.compile(
        r'%\([^)]+\)[#0\- +]*\d*(?:\.\d+)?[a-zA-Z]'
        r'|%[#0\- +]*\d*(?:\.\d+)?[a-zA-Z%]'
        r'|\{[^{}]*\}'
        r'|<[^>]+>'
    )

    # ===================================
    # PRESERVE ORIGINAL WHITESPACE
    # ===================================

    @staticmethod
    def preserve_whitespace(source, translated):

        if not source.strip() or not translated.strip():
            return translated

        leading = source[
            :len(source) - len(source.lstrip())
        ]

        trailing = source[
            len(source.rstrip()):
        ]

        return leading + translated.strip() + trailing

    # ===================================
    # REPAIR EXISTING NEWLINES
    # ===================================

    def repair_newlines(self, source, translated):

        if (
            source.startswith('\n') != translated.startswith('\n')
            or source.endswith('\n') != translated.endswith('\n')
        ):

            return self.preserve_whitespace(
                source,
                translated
            )

        return translated

    # ===================================
    # SAFE TRANSLATION
    # ===================================

    def translate_safely(self, text):

        # Keep the restaurant slogan in English.

        if text.strip().upper() == 'TASTE THE FIRE.':
            return text

        tokens = []

        def protect(match):

            index = len(tokens)
            tokens.append(match.group())

            return f'ZXQPH{index}QXZ'

        protected = self.TOKEN_PATTERN.sub(
            protect,
            text
        )

        translated = translate_text(
            protected,
            'en',
            'el'
        )

        markers = re.findall(
            r'ZXQPH\d+QXZ',
            translated
        )

        expected = [
            f'ZXQPH{i}QXZ'
            for i in range(len(tokens))
        ]

        if markers != expected:

            raise TranslationServiceError(
                'Translation modified protected placeholders.'
            )

        for index, token in enumerate(tokens):

            translated = translated.replace(
                f'ZXQPH{index}QXZ',
                token
            )

        if not translated.strip():

            raise TranslationServiceError(
                'Empty translation.'
            )

        return self.preserve_whitespace(
            text,
            translated
        )

    # ===================================
    # MAIN COMMAND
    # ===================================

    def handle(self, *args, **options):

        self.stdout.write(
            'Extracting translation messages...'
        )

        ignore_args = [
            '--ignore=.venv/*',
            '--ignore=media/*',
            '--ignore=staticfiles/*',
            '--ignore=node_modules/*',
        ]

        # Extract Django and JavaScript translations.

        for domain in ('django', 'djangojs'):

            call_command(
                'makemessages',
                '-l', 'el',
                '-d', domain,
                *ignore_args
            )

        locale_dir = (
            settings.BASE_DIR
            / 'locale'
            / 'el'
            / 'LC_MESSAGES'
        )

        translated_count = 0
        repaired_count = 0
        skipped_count = 0

        # Process all Greek translation files.

        for po_path in locale_dir.glob('*.po'):

            self.stdout.write(
                f'Processing {po_path.name}...'
            )

            po = polib.pofile(str(po_path))

            for entry in po:

                if entry.obsolete:
                    continue

                # Never translate the restaurant slogan.

                if entry.msgid.strip().upper() == 'TASTE THE FIRE.':

                    entry.msgstr = entry.msgid
                    continue

                # Keep fuzzy translations for review.

                if 'fuzzy' in entry.flags:

                    skipped_count += 1
                    continue

                # ===================================
                # REPAIR EXISTING TRANSLATIONS
                # ===================================

                repaired = False

                if entry.msgid_plural:

                    for index, source_text in (
                        (0, entry.msgid),
                        (1, entry.msgid_plural),
                    ):

                        existing = entry.msgstr_plural.get(index)

                        if existing:

                            fixed = self.repair_newlines(
                                source_text,
                                existing
                            )

                            if fixed != existing:

                                entry.msgstr_plural[index] = fixed
                                repaired = True

                elif entry.msgstr:

                    fixed = self.repair_newlines(
                        entry.msgid,
                        entry.msgstr
                    )

                    if fixed != entry.msgstr:

                        entry.msgstr = fixed
                        repaired = True

                if repaired:

                    repaired_count += 1

                # ===================================
                # TRANSLATE MISSING MESSAGES
                # ===================================

                try:

                    if entry.msgid_plural:

                        forms = dict(
                            entry.msgstr_plural
                        )

                        for index, source_text in (
                            (0, entry.msgid),
                            (1, entry.msgid_plural),
                        ):

                            if not forms.get(index):

                                forms[index] = (
                                    self.translate_safely(
                                        source_text
                                    )
                                )

                        if forms != entry.msgstr_plural:

                            entry.msgstr_plural = forms
                            translated_count += 1

                    elif not entry.msgstr:

                        entry.msgstr = self.translate_safely(
                            entry.msgid
                        )

                        translated_count += 1

                except TranslationServiceError as exc:

                    skipped_count += 1

                    self.stderr.write(
                        f'Skipped {entry.msgid}: {exc}'
                    )

            po.save()

        # ===================================
        # COMPILE TRANSLATIONS
        # ===================================

        self.stdout.write(
            'Compiling translations...'
        )

        call_command(
            'compilemessages',
            '-l', 'el',
            *ignore_args
        )

        # ===================================
        # RESULTS
        # ===================================

        self.stdout.write(
            self.style.SUCCESS(
                'Translation synchronization completed.'
            )
        )

        self.stdout.write(
            f'Translated messages: {translated_count}'
        )

        self.stdout.write(
            f'Repaired messages: {repaired_count}'
        )

        self.stdout.write(
            f'Messages requiring review: {skipped_count}'
        )