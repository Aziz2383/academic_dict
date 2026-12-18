from django.test import SimpleTestCase

from dictionary.normalize import MAX_QUERY_LENGTH, is_valid_query, normalize


class NormalizeTests(SimpleTestCase):
    def test_english_casefold_and_whitespace(self):
        self.assertEqual(normalize("  Analyse   Data ", "en"), "analyse data")

    def test_russian_yo(self):
        self.assertEqual(normalize("Ёлка", "ru"), "елка")

    def test_turkish_dotted_and_dotless_i(self):
        self.assertEqual(normalize("ISTANBUL", "tr"), "ıstanbul")
        self.assertEqual(normalize("İstanbul", "tr"), "istanbul")

    def test_uzbek_cyrillic_and_latin_give_same_key(self):
        self.assertEqual(normalize("Ўзбекистон", "uz"), normalize("Oʻzbekiston", "uz"))
        self.assertEqual(normalize("ғалаба", "uz"), normalize("g‘alaba", "uz"))

    def test_uzbek_initial_ye(self):
        self.assertEqual(normalize("ер", "uz"), "yer")

    def test_chinese_unchanged(self):
        self.assertEqual(normalize("学习", "zh"), "学习")

    def test_query_length_limits(self):
        self.assertFalse(is_valid_query(""))
        self.assertFalse(is_valid_query("   "))
        self.assertFalse(is_valid_query("a" * (MAX_QUERY_LENGTH + 1)))
        self.assertTrue(is_valid_query("analysis"))
