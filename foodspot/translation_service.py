import json

from urllib.request import Request, urlopen
from urllib.error import URLError

from django.conf import settings


class TranslationServiceError(Exception):
    pass


def translate_text(text, source, target):

    if source not in ('en', 'el'):
        raise ValueError('Unsupported source language.')

    if target not in ('en', 'el'):
        raise ValueError('Unsupported target language.')

    if not text or not text.strip():
        return text

    if source == target:
        return text

    url = f"{settings.LIBRETRANSLATE_URL.rstrip('/')}/translate"

    payload = {
        'q': text,
        'source': source,
        'target': target,
        'format': 'text',
    }

    request = Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={
            'Content-Type': 'application/json; charset=utf-8'
        },
        method='POST'
    )

    try:

        with urlopen(
            request,
            timeout=settings.LIBRETRANSLATE_TIMEOUT
        ) as response:

            result = json.loads(
                response.read().decode('utf-8')
            )

    except (URLError, TimeoutError, ValueError) as exc:

        raise TranslationServiceError(
            'Translation service is unavailable.'
        ) from exc

    if not isinstance(result, dict):
        raise TranslationServiceError(
            'Invalid translation response.'
        )

    translated_text = result.get('translatedText')

    if not isinstance(translated_text, str):
        raise TranslationServiceError(
            'Invalid translation response.'
        )

    return translated_text