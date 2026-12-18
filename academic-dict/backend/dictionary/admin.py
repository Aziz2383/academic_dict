from django.contrib import admin

from . import models


@admin.register(models.Source)
class SourceAdmin(admin.ModelAdmin):
    list_display = ["name", "license", "url"]


@admin.register(models.Language)
class LanguageAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "fts_config", "is_active"]


class WordFormInline(admin.TabularInline):
    model = models.WordForm
    extra = 0
    readonly_fields = ["normalized"]  # computed on save, editors don't type it


class SenseInline(admin.StackedInline):
    model = models.Sense
    extra = 0
    show_change_link = True


@admin.register(models.Lexeme)
class LexemeAdmin(admin.ModelAdmin):
    list_display = ["lemma", "pos", "language", "level", "frequency_rank"]
    list_filter = ["language", "pos", "level"]
    search_fields = ["lemma"]
    inlines = [WordFormInline, SenseInline]


class TranslationInline(admin.TabularInline):
    model = models.Translation
    extra = 0


@admin.register(models.Sense)
class SenseAdmin(admin.ModelAdmin):
    list_display = ["lexeme", "order"]
    search_fields = ["lexeme__lemma"]
    inlines = [TranslationInline]


@admin.register(models.Sentence)
class SentenceAdmin(admin.ModelAdmin):
    list_display = ["text", "language", "source", "author"]
    list_filter = ["language", "source"]
    search_fields = ["text"]


@admin.register(models.WordList)
class WordListAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "source"]
