from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Enable pg_trgm before any model uses trigram indexes."""

    initial = True
    dependencies = []
    operations = [TrigramExtension()]
