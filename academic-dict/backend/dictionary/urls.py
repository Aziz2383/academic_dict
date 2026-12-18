from django.urls import path

from . import views

urlpatterns = [
    path("autocomplete", views.AutocompleteView.as_view()),
    path("search", views.SearchView.as_view()),
    path("words/<int:pk>", views.WordDetailView.as_view()),
    path("words/<int:pk>/examples", views.WordExamplesView.as_view()),
    path("lists/<slug:code>", views.WordListView.as_view()),
    path("sources", views.SourcesView.as_view()),
]
