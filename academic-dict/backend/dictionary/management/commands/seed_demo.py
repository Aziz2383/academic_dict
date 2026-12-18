"""Load a tiny hand-written demo dataset for local development.

    python manage.py seed_demo

Safe to run more than once. Real data comes later from import scripts.
"""

from django.core.management.base import BaseCommand
from django.db import transaction

from dictionary import models

LANGUAGES = [
    ("en", "English", "english"),
    ("ru", "Русский", "russian"),
    ("uz", "Oʻzbekcha", "simple"),
    ("tr", "Türkçe", "simple"),
    ("zh", "中文", "simple"),
]

# lemma, pos, forms, definition, {lang: (translation, alt_script)}
WORDS = [
    ("analyse", "verb", ["analyse", "analysed", "analyses", "analysing", "analyze"],
     "to examine something in detail",
     {"ru": ("анализировать", ""), "uz": ("tahlil qilmoq", "таҳлил қилмоқ"),
      "tr": ("analiz etmek", ""), "zh": ("分析", "fēnxī")}),
    ("evidence", "noun", ["evidence"],
     "facts or information showing whether something is true",
     {"ru": ("доказательство", ""), "uz": ("dalil", "далил"),
      "tr": ("kanıt", ""), "zh": ("证据", "zhèngjù")}),
    ("significant", "adj", ["significant"],
     "large or important enough to be noticed",
     {"ru": ("значительный", ""), "uz": ("muhim", "муҳим"),
      "tr": ("önemli", ""), "zh": ("重要的", "zhòngyào de")}),
]

# (english sentence, word lemma, (start, end), {lang: (text, alt_script)})
SENTENCES = [
    ("We analysed the data carefully.", "analyse", (3, 11),
     {"ru": ("Мы тщательно проанализировали данные.", ""),
      "uz": ("Biz ma'lumotlarni diqqat bilan tahlil qildik.", "Биз маълумотларни диққат билан таҳлил қилдик."),
      "tr": ("Verileri dikkatlice analiz ettik.", ""),
      "zh": ("我们仔细分析了数据。", "")}),
    ("There is no evidence for this claim.", "evidence", (12, 20),
     {"ru": ("Нет доказательств этого утверждения.", ""),
      "uz": ("Bu da'vo uchun dalil yo'q.", "Бу даъво учун далил йўқ."),
      "tr": ("Bu iddia için kanıt yok.", ""),
      "zh": ("这个说法没有证据。", "")}),
]


class Command(BaseCommand):
    help = "Load a small demo dataset (5 languages, 3 words, 2 example sentences)."

    @transaction.atomic
    def handle(self, *args, **options):
        source, _ = models.Source.objects.get_or_create(
            name="Demo data",
            defaults={
                "url": "https://example.org/demo",
                "license": "CC0",
                "attribution_text": "Hand-written demo data for local development.",
            },
        )
        langs = {}
        for code, name, fts in LANGUAGES:
            langs[code], _ = models.Language.objects.update_or_create(
                code=code, defaults={"name": name, "fts_config": fts}
            )

        lexemes = {}
        for lemma, pos, forms, definition, translations in WORDS:
            lex, _ = models.Lexeme.objects.get_or_create(language=langs["en"], lemma=lemma, pos=pos)
            lexemes[lemma] = lex
            for form in forms:
                if not models.WordForm.objects.filter(lexeme=lex, form=form, script="latn").exists():
                    models.WordForm.objects.create(lexeme=lex, form=form, script="latn")
            sense, _ = models.Sense.objects.get_or_create(lexeme=lex, order=1, defaults={"definition": definition})
            for code, (text, alt) in translations.items():
                models.Translation.objects.get_or_create(
                    sense=sense, target_language=langs[code], text=text,
                    defaults={"text_alt_script": alt, "source": source},
                )

        for i, (text, lemma, (start, end), targets) in enumerate(SENTENCES):
            src_sentence, _ = models.Sentence.objects.get_or_create(
                source=source, external_id=f"demo-en-{i}", defaults={"language": langs["en"], "text": text}
            )
            models.Occurrence.objects.get_or_create(
                sentence=src_sentence, lexeme=lexemes[lemma], start=start, end=end
            )
            for code, (t_text, t_alt) in targets.items():
                tgt_sentence, _ = models.Sentence.objects.get_or_create(
                    source=source, external_id=f"demo-{code}-{i}",
                    defaults={"language": langs[code], "text": t_text, "text_alt_script": t_alt},
                )
                models.SentencePair.objects.get_or_create(
                    source_sentence=src_sentence, target_sentence=tgt_sentence
                )

        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
