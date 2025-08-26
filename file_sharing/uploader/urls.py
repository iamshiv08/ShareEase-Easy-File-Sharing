from django.contrib import admin
from django.urls import path, include
from uploader import views

urlpatterns = [
    path("", views.home, name="home"),
    path("d/<str:code>/", views.download_page, name="download_page"),
    path(
        "d/<str:code>/file/<int:file_id>/",
        views.download_file,
        name="download_single_file",
    ),
    path("d/<str:code>/all/", views.download_file, name="download_all_files"),
]
