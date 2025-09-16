# entrez_api/urls.py
from django.urls import path, include
from .views import health_check, nucleotide_regex_match


urlpatterns = [
    path("health-check", health_check, name="health_check"),
    path("nucleotide-sequence/regex-match", nucleotide_regex_match, name="nucleotide_regex_match"),
]
