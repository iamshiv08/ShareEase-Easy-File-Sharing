# uploader/models.py
import os
import zipfile
import random
import string
from datetime import timedelta
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password


def generate_download_code():
    # 6-digit numeric code
    return ''.join(random.choices(string.digits, k=6))


class UploadedFile(models.Model):
    # Core
    download_code = models.CharField(max_length=6, default=generate_download_code, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    zip_file = models.FileField(upload_to='zips/', blank=True, null=True)

    # Security
    is_password_protected = models.BooleanField(default=False)
    password_hash = models.CharField(max_length=255, blank=True, null=True)

    # Download control
    max_downloads = models.PositiveIntegerField(default=0, help_text="0 means unlimited")
    download_count = models.PositiveIntegerField(default=0)

    # Expiration
    expires_at = models.DateTimeField(blank=True, null=True)

    def set_password(self, raw_password):
        if raw_password:
            self.is_password_protected = True
            self.password_hash = make_password(raw_password) # Hash the password for security
        else:
            self.is_password_protected = False
            self.password_hash = None

    def check_password(self, raw_password):
        if not self.is_password_protected:
            return True
        if not self.password_hash:
            return False
        return check_password(raw_password, self.password_hash)

    def set_expiry(self, hours=48):
        self.expires_at = timezone.now() + timedelta(hours=hours)

    @property
    def is_expired(self):
        return self.expires_at and timezone.now() >= self.expires_at # Check if current time is past expiry

    def increment_downloads(self):
        self.download_count = models.F('download_count') + 1 
        self.save(update_fields=['download_count'])
        self.refresh_from_db(fields=['download_count'])

    def create_zip(self):
        # Create ZIP only if more than one file
        if self.files.count() <= 1:
            return

        zip_filename = f"download_{self.download_code}.zip"
        zip_path = os.path.join(settings.MEDIA_ROOT, 'zips', zip_filename) # Full path to save the zip
        os.makedirs(os.path.dirname(zip_path), exist_ok=True) # Ensure directory exists

        with zipfile.ZipFile(zip_path, 'w') as zipf: 
            for file_item in self.files.all(): 
                file_path = file_item.file.path 
                # Use the original name inside the archive
                zipf.write(file_path, arcname=file_item.original_name)

        self.zip_file.name = os.path.join('zips', zip_filename)
        self.save()

    def delete_files_from_storage(self):
        # Delete all associated files and zip from storage
        for f in self.files.all():
            try:
                if f.file and os.path.exists(f.file.path):
                    os.remove(f.file.path)
            except Exception:
                pass
        if self.zip_file:
            try:
                zp = self.zip_file.path
                if os.path.exists(zp):
                    os.remove(zp)
            except Exception:
                pass

    def delete(self, using=None, keep_parents=False):
        # Ensure files are removed from storage
        self.delete_files_from_storage()
        return super().delete(using=using, keep_parents=keep_parents)


class FileItem(models.Model):
    file = models.FileField(upload_to='uploads/')
    original_name = models.CharField(max_length=255)
    size = models.PositiveIntegerField()
    uploaded_file = models.ForeignKey(
        UploadedFile,
        related_name='files',
        on_delete=models.CASCADE # Cascade delete if UploadedFile is deleted
    )
