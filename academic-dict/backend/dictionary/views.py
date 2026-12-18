"""Public read-only API v1.

All views here are intentionally public (AllowAny): the dictionary is open
content. Abuse is limited by throttling, query-length limits, bounded
pagination and the DB statement timeout.
"""

import hashlib

from django.contrib.postgres.search import TrigramSimilarity
from django.core.cache import cache
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle
from rest_framework.views import APIView

from . import models, serializers
from .normalize import normalize
from .pagination import BoundedPageNumberPagination

AUTOCOMPLETE_LIMIT = 10
SEARCH_LIMIT = 10
TRIGRAM_THRESHOLD = 0.3
CACHE_SECONDS = 300


def _cache_key(prefix: str, *parts: str) -> str:
    # Hash user input so it never ends up raw in a cache key.
    digest = hashlib.sha256("\x1f".join(parts).encode()).hexdigest()
    return f"{prefix}:{digest}"


def _translations_prefetch(target_lang: str) -> Prefetch:
    return Prefetch(
        "senses__translations",
        queryset=models.Translation.objects.filter(target_language__code=target_lang),
        to_attr="target_translations",
    )


class PublicAPIView(APIView):
    permission_classes = [AllowAny]  # public dictionary content, see module docstring
    throttle_classes = [AnonRateThrottle, ScopedRateThrottle]


class AutocompleteView(PublicAPIView):
    throttle_scope = "autocomplete"

    def get(self, request):
        params = serializers.AutocompleteQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        lang = params.validated_data["lang"]
        key = normalize(params.validated_data["q"], lang)

        cache_key = _cache_key("ac", lang, key)
        data = cache.get(cache_key)
        if data is None:
            lexemes = (
                models.Lexeme.objects.filter(language__code=lang, forms__normalized__startswith=key)
                .distinct()
                .order_by("frequency_rank", "lemma")[:AUTOCOMPLETE_LIMIT]
            )
            data = serializers.SuggestionOut(lexemes, many=True).data
            cache.set(cache_key, data, CACHE_SECONDS)
        return Response({"results": data})


class SearchView(PublicAPIView):
    throttle_scope = "search"

    def get(self, request):
        params = serializers.SearchQuery(
            data={
                "q": request.query_params.get("q"),
                "source_lang": request.query_params.get("from"),
                "target_lang": request.query_params.get("to"),
            }
        )
        params.is_valid(raise_exception=True)
        src = params.validated_data["source_lang"]
        tgt = params.validated_data["target_lang"]
        key = normalize(params.validated_data["q"], src)

        base = models.Lexeme.objects.filter(language__code=src).select_related("language")
        lexemes = list(
            base.filter(forms__normalized=key)
            .distinct()
            .prefetch_related("forms", "list_memberships__word_list", _translations_prefetch(tgt))
            .order_by("frequency_rank", "lemma")[:SEARCH_LIMIT]
        )
        fuzzy = False
        if not lexemes:
            # No exact match: fall back to typo-tolerant trigram search.
            fuzzy = True
            ids = (
                models.WordForm.objects.filter(lexeme__language__code=src)
                .annotate(similarity=TrigramSimilarity("normalized", key))
                .filter(similarity__gte=TRIGRAM_THRESHOLD)
                .order_by("-similarity")
                .values_list("lexeme_id", flat=True)[: SEARCH_LIMIT * 3]
            )
            ordered_ids = list(dict.fromkeys(ids))[:SEARCH_LIMIT]
            by_id = base.prefetch_related(
                "forms", "list_memberships__word_list", _translations_prefetch(tgt)
            ).in_bulk(ordered_ids)
            lexemes = [by_id[i] for i in ordered_ids if i in by_id]

        return Response({"fuzzy": fuzzy, "results": serializers.WordOut(lexemes, many=True).data})


class WordDetailView(PublicAPIView):
    def get(self, request, pk: int):
        params = serializers.TargetQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        lexeme = get_object_or_404(
            models.Lexeme.objects.select_related("language").prefetch_related(
                "forms", "list_memberships__word_list", _translations_prefetch(params.validated_data["to"])
            ),
            pk=pk,
        )
        return Response(serializers.WordOut(lexeme).data)


class WordExamplesView(PublicAPIView):
    throttle_scope = "search"

    def get(self, request, pk: int):
        params = serializers.TargetQuery(data=request.query_params)
        params.is_valid(raise_exception=True)
        get_object_or_404(models.Lexeme, pk=pk)

        # Import stores pairs in both directions, so the word is always on the source side.
        pairs = (
            models.SentencePair.objects.filter(
                source_sentence__occurrences__lexeme_id=pk,
                target_sentence__language__code=params.validated_data["to"],
            )
            .select_related("source_sentence__source", "target_sentence__source")
            .prefetch_related(
                Prefetch(
                    "source_sentence__occurrences",
                    queryset=models.Occurrence.objects.filter(lexeme_id=pk).order_by("start"),
                    to_attr="word_occurrences",
                )
            )
            .distinct()
            .order_by("-quality", "id")
        )

        paginator = BoundedPageNumberPagination()
        page = paginator.paginate_queryset(pairs, request, view=self)
        items = [
            {
                "source": pair.source_sentence,
                "target": pair.target_sentence,
                "highlights": pair.source_sentence.word_occurrences,
            }
            for pair in page
        ]
        return paginator.get_paginated_response(serializers.ExampleOut(items, many=True).data)


class WordListView(PublicAPIView):
    def get(self, request, code: str):
        word_list = get_object_or_404(models.WordList, code=code)

        memberships = (
            word_list.memberships.select_related("lexeme")
            .order_by("sublist", "rank", "lexeme__lemma")
        )
        paginator = BoundedPageNumberPagination()
        page = paginator.paginate_queryset(memberships, request, view=self)
        data = [
            {"id": m.lexeme.id, "lemma": m.lexeme.lemma, "pos": m.lexeme.pos, "sublist": m.sublist}
            for m in page
        ]
        return paginator.get_paginated_response(data)


class SourcesView(PublicAPIView):
    def get(self, request):
        return Response({"results": serializers.SourceOut(models.Source.objects.order_by("name"), many=True).data})


@require_GET
def healthz(request):
    # Liveness only: no versions, hostnames or DB details.
    return JsonResponse({"status": "ok"})
