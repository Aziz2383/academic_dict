"""Explicit output DTOs: only the fields the client needs, never whole models."""

from rest_framework import serializers

from . import models
from .normalize import is_valid_query


# --- Input validation -------------------------------------------------------

def _active_language_codes() -> list[str]:
    return list(models.Language.objects.filter(is_active=True).values_list("code", flat=True))


class LanguageField(serializers.CharField):
    def to_internal_value(self, data):
        value = super().to_internal_value(data)
        if value not in _active_language_codes():
            raise serializers.ValidationError("Unknown language.")
        return value


class AutocompleteQuery(serializers.Serializer):
    q = serializers.CharField(max_length=100, trim_whitespace=True)
    lang = LanguageField(max_length=10)

    def validate_q(self, value):
        if not is_valid_query(value):
            raise serializers.ValidationError("Invalid query.")
        return value


class SearchQuery(serializers.Serializer):
    q = serializers.CharField(max_length=100, trim_whitespace=True)
    source_lang = LanguageField(max_length=10)
    target_lang = LanguageField(max_length=10)

    def validate_q(self, value):
        if not is_valid_query(value):
            raise serializers.ValidationError("Invalid query.")
        return value


class TargetQuery(serializers.Serializer):
    to = LanguageField(max_length=10)


# --- Output DTOs ------------------------------------------------------------

class SuggestionOut(serializers.Serializer):
    id = serializers.IntegerField()
    lemma = serializers.CharField()
    pos = serializers.CharField()


class TranslationOut(serializers.Serializer):
    text = serializers.CharField()
    text_alt_script = serializers.CharField()


class SenseOut(serializers.Serializer):
    order = serializers.IntegerField()
    definition = serializers.CharField()
    # Filled by the view with translations into the requested language only.
    translations = TranslationOut(many=True, source="target_translations")


class WordFormOut(serializers.Serializer):
    form = serializers.CharField()
    script = serializers.CharField()


class ListOut(serializers.Serializer):
    code = serializers.CharField(source="word_list.code")
    name = serializers.CharField(source="word_list.name")
    sublist = serializers.IntegerField(allow_null=True)


class WordOut(serializers.Serializer):
    id = serializers.IntegerField()
    lemma = serializers.CharField()
    pos = serializers.CharField()
    language = serializers.CharField(source="language.code")
    level = serializers.CharField()
    forms = WordFormOut(many=True)
    senses = SenseOut(many=True)
    lists = ListOut(many=True, source="list_memberships")


class SentenceOut(serializers.Serializer):
    text = serializers.CharField()
    text_alt_script = serializers.CharField()
    author = serializers.CharField()
    source = serializers.CharField(source="source.name")


class HighlightOut(serializers.Serializer):
    start = serializers.IntegerField()
    end = serializers.IntegerField()


class ExampleOut(serializers.Serializer):
    source = SentenceOut()
    target = SentenceOut()
    highlights = HighlightOut(many=True)


class SourceOut(serializers.Serializer):
    name = serializers.CharField()
    url = serializers.URLField()
    license = serializers.CharField()
    attribution_text = serializers.CharField()
