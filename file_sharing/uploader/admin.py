from django.contrib import admin
from .models import UploadedFile, FileItem


class FileItemInline(admin.TabularInline): # TabularInline means it will show them in a table format (rows and columns).
    model = FileItem
    extra = 0 # This means no extra empty forms will be shown by default.
    readonly_fields = ('original_name', 'size',)


@admin.register(UploadedFile) # This registers the UploadedFile model with the admin site using the decorator.

class UploadedFileAdmin(admin.ModelAdmin): # This defines how the UploadedFile model should behave in the admin — like what to display, filter, or make read-only.
    list_display = ('download_code', 'created_at', 'download_count', 'max_downloads', 'is_password_protected', 'expires_at')
    list_filter = ('is_password_protected',)
    inlines = [FileItemInline]
    readonly_fields = ('download_count', 'created_at',)
