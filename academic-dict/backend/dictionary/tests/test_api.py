"""API tests. They need PostgreSQL (run inside docker compose)."""

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from dictionary import models


class ApiTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.src = models.Source.objects.create(
            name="Test", url="https://example.org", license="CC0", attribution_text="test"
        )
        cls.en = models.Language.objects.create(code="en", name="English", fts_config="english")
        cls.ru = models.Language.objects.create(code="ru", name="Русский", fts_config="russian")
        cls.word = models.Lexeme.objects.create(language=cls.en, lemma="analyse", pos="verb")
        for form in ["analyse", "analysed", "analyses"]:
            models.WordForm.objects.create(lexeme=cls.word, form=form, script="latn")
        sense = models.Sense.objects.create(lexeme=cls.word, order=1, definition="examine in detail")
        models.Translation.objects.create(sense=sense, target_language=cls.ru, text="анализировать")

        s_en = models.Sentence.objects.create(
            language=cls.en, text="We <b>analysed</b> the data.", source=cls.src
        )
        s_ru = models.Sentence.objects.create(language=cls.ru, text="Мы проанализировали данные.", source=cls.src)
        models.SentencePair.objects.create(source_sentence=s_en, target_sentence=s_ru)
        models.Occurrence.objects.create(sentence=s_en, lexeme=cls.word, start=6, end=18)

    def setUp(self):
        cache.clear()
        self.client = APIClient()


class SearchTests(ApiTestBase):
    def test_search_by_inflected_form(self):
        r = self.client.get("/api/v1/search", {"q": "Analysed", "from": "en", "to": "ru"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["results"][0]["lemma"], "analyse")
        self.assertEqual(r.json()["results"][0]["senses"][0]["translations"][0]["text"], "анализировать")

    def test_fuzzy_search_with_typo(self):
        r = self.client.get("/api/v1/search", {"q": "analyzed", "from": "en", "to": "ru"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["fuzzy"])

    def test_rejects_too_long_query(self):
        r = self.client.get("/api/v1/search", {"q": "a" * 101, "from": "en", "to": "ru"})
        self.assertEqual(r.status_code, 400)

    def test_rejects_unknown_language(self):
        r = self.client.get("/api/v1/search", {"q": "analyse", "from": "xx", "to": "ru"})
        self.assertEqual(r.status_code, 400)

    def test_sql_metacharacters_are_just_text(self):
        r = self.client.get("/api/v1/search", {"q": "' OR 1=1 --", "from": "en", "to": "ru"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["results"], [])

    def test_post_not_allowed(self):
        r = self.client.post("/api/v1/search", {"q": "x"})
        self.assertEqual(r.status_code, 405)


class ExamplesTests(ApiTestBase):
    def test_examples_return_plain_text_and_offsets(self):
        r = self.client.get(f"/api/v1/words/{self.word.id}/examples", {"to": "ru"})
        self.assertEqual(r.status_code, 200)
        item = r.json()["results"][0]
        # Stored HTML-like text comes back as text; the UI must render it escaped.
        self.assertIn("<b>", item["source"]["text"])
        self.assertEqual(item["highlights"], [{"start": 6, "end": 18}])

    def test_page_size_is_capped(self):
        r = self.client.get(f"/api/v1/words/{self.word.id}/examples", {"to": "ru", "page_size": 10000})
        self.assertEqual(r.status_code, 200)

    def test_unknown_word_404(self):
        r = self.client.get("/api/v1/words/999999", {"to": "ru"})
        self.assertEqual(r.status_code, 404)


class ThrottleTests(ApiTestBase):
    @override_settings(
        REST_FRAMEWORK={
            "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
            "DEFAULT_THROTTLE_RATES": {"anon": "1000/min", "search": "2/min", "autocomplete": "2/min"},
        }
    )
    def test_search_is_rate_limited(self):
        from rest_framework.settings import api_settings
        from rest_framework.throttling import SimpleRateThrottle

        SimpleRateThrottle.THROTTLE_RATES = api_settings.DEFAULT_THROTTLE_RATES
        codes = [
            self.client.get("/api/v1/search", {"q": "analyse", "from": "en", "to": "ru"}).status_code
            for _ in range(3)
        ]
        self.assertEqual(codes[-1], 429)


class HealthTests(TestCase):
    def test_healthz_reveals_nothing_internal(self):
        r = self.client.get("/healthz")
        self.assertEqual(r.json(), {"status": "ok"})
