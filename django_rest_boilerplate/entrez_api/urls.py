# entrez_api/urls.py
from django.urls import path, include
from .views import health_check, nucleotide_regex_match, regex_result


urlpatterns = [
    path("health-check", health_check, name="health_check"),
    path("nucleotide-sequence/<int:nucleotide_id>/regex-match", nucleotide_regex_match, name="nucleotide_regex_match"),
    path("nucleotide-sequence/regex-result/<str:task_id>", regex_result, name="nucleotide_regex_match"),
]
