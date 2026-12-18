"""Data model from the architecture doc (section 4)."""

from django.contrib.postgres.indexes import GinIndex
from django.db import models


class Source(models.Model):
    """Where data came from. Every imported record points here for license attribution."""

    name = models.CharField(max_length=200, unique=True)
    url = models.URLField()
    license = models.CharField(max_length=100)
    attribution_text = models.TextField()

    def __str__(self):
        return self.name


class Language(models.Model):
    code = models.CharField(max_length=10, unique=True)  # ISO code: en, ru, uz, tr, zh
    name = models.CharField(max_length=100)
    fts_config = models.CharField(max_length=50, default="simple")  # PostgreSQL text search config
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return self.code


class PartOfSpeech(models.TextChoices):
    NOUN = "noun", "noun"
    VERB = "verb", "verb"
    ADJ = "adj", "adjective"
    ADV = "adv", "adverb"
    PRON = "pron", "pronoun"
    PREP = "prep", "preposition"
    CONJ = "conj", "conjunction"
    PHRASE = "phrase", "phrase"
    OTHER = "other", "other"


class Lexeme(models.Model):
    language = models.ForeignKey(Language, on_delete=models.PROTECT, related_name="lexemes")
    lemma = models.CharField(max_length=200)
    pos = models.CharField(max_length=10, choices=PartOfSpeech.choices)
    frequency_rank = models.PositiveIntegerField(null=True, blank=True)
    level = models.CharField(max_length=10, blank=True)  # e.g. CEFR B2 or HSK 4
    source = models.ForeignKey(Source, on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["language", "lemma", "pos"], name="uniq_lexeme"),
        ]
        indexes = [models.Index(fields=["language", "lemma"])]

    def __str__(self):
        return f"{self.lemma} ({self.pos}, {self.language_id})"


class Script(models.TextChoices):
    LATIN = "latn", "Latin"
    CYRILLIC = "cyrl", "Cyrillic"
    HAN_SIMPLIFIED = "hans", "Han (simplified)"
    HAN_TRADITIONAL = "hant", "Han (traditional)"
    PINYIN = "pinyin", "Pinyin"


class WordForm(models.Model):
    """Every form a user may type: inflections, the other Uzbek script, pinyin."""

    lexeme = models.ForeignKey(Lexeme, on_delete=models.CASCADE, related_name="forms")
    form = models.CharField(max_length=200)
    normalized = models.CharField(max_length=200)  # dictionary.normalize.normalize(form, lang)
    script = models.CharField(max_length=10, choices=Script.choices)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["lexeme", "form", "script"], name="uniq_word_form"),
        ]
        indexes = [
            models.Index(fields=["normalized"]),
            # Prefix search for autocomplete.
            models.Index(fields=["normalized"], name="wordform_norm_prefix", opclasses=["varchar_pattern_ops"]),
            # Typo-tolerant search.
            GinIndex(fields=["normalized"], name="wordform_norm_trgm", opclasses=["gin_trgm_ops"]),
        ]

    def save(self, *args, **kwargs):
        # The search key is always derived from the form, never typed by hand.
        from .normalize import normalize

        self.normalized = normalize(self.form, self.lexeme.language.code)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.form


class Sense(models.Model):
    lexeme = models.ForeignKey(Lexeme, on_delete=models.CASCADE, related_name="senses")
    order = models.PositiveSmallIntegerField(default=1)
    definition = models.TextField(blank=True)

    class Meta:
        ordering = ["lexeme", "order"]

    def __str__(self):
        return f"{self.lexeme.lemma} #{self.order}"


class Translation(models.Model):
    sense = models.ForeignKey(Sense, on_delete=models.CASCADE, related_name="translations")
    target_language = models.ForeignKey(Language, on_delete=models.PROTECT)
    text = models.CharField(max_length=300)
    text_alt_script = models.CharField(max_length=300, blank=True)  # e.g. Uzbek Cyrillic
    source = models.ForeignKey(Source, on_delete=models.PROTECT, null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["sense", "target_language"])]

    def __str__(self):
        return self.text


class Sentence(models.Model):
    language = models.ForeignKey(Language, on_delete=models.PROTECT)
    text = models.TextField()  # plain text only, never HTML
    text_alt_script = models.TextField(blank=True)
    source = models.ForeignKey(Source, on_delete=models.PROTECT)
    external_id = models.CharField(max_length=100, blank=True)  # id in the source corpus
    author = models.CharField(max_length=200, blank=True)  # needed for CC BY attribution

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["source", "external_id"],
                condition=~models.Q(external_id=""),
                name="uniq_sentence_external",
            ),
        ]

    def __str__(self):
        return self.text[:60]


class SentencePair(models.Model):
    source_sentence = models.ForeignKey(Sentence, on_delete=models.CASCADE, related_name="pairs_as_source")
    target_sentence = models.ForeignKey(Sentence, on_delete=models.CASCADE, related_name="pairs_as_target")
    quality = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source_sentence", "target_sentence"], name="uniq_pair"),
        ]


class Occurrence(models.Model):
    """Where a lexeme occurs in a sentence. Offsets let the UI highlight without HTML."""

    sentence = models.ForeignKey(Sentence, on_delete=models.CASCADE, related_name="occurrences")
    lexeme = models.ForeignKey(Lexeme, on_delete=models.CASCADE, related_name="occurrences")
    start = models.PositiveIntegerField()
    end = models.PositiveIntegerField()

    class Meta:
        indexes = [models.Index(fields=["lexeme"])]
        constraints = [
            models.CheckConstraint(condition=models.Q(end__gt=models.F("start")), name="occurrence_end_after_start"),
        ]


class WordList(models.Model):
    code = models.SlugField(max_length=50, unique=True)  # nawl, awl, hsk4 ...
    name = models.CharField(max_length=200)
    source = models.ForeignKey(Source, on_delete=models.PROTECT)

    def __str__(self):
        return self.name


class ListMembership(models.Model):
    word_list = models.ForeignKey(WordList, on_delete=models.CASCADE, related_name="memberships")
    lexeme = models.ForeignKey(Lexeme, on_delete=models.CASCADE, related_name="list_memberships")
    sublist = models.PositiveSmallIntegerField(null=True, blank=True)
    rank = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["word_list", "lexeme"], name="uniq_list_membership"),
        ]
