from django import forms
from django.core.exceptions import ValidationError
from .models import UploadedFile, FileItem


class MultipleFileInput(forms.ClearableFileInput): # Custom widget to allow multiple file selection
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, label='Select files', help_text='', required=True):
        widget = MultipleFileInput() 
        super().__init__(label=label, help_text=help_text, required=required, widget=widget)

    def clean(self, data, initial=None):
        if isinstance(data, (list, tuple)): # If multiple files were uploaded
            return [self.validate_file_size(file) for file in data] 
        return self.validate_file_size(data) # # If multiple files were uploaded, it validates each one using validate_file_size

    def validate_file_size(self, file): 
        max_size = 1024 * 1024 * 1024  # 1GB
        if file.size > max_size:
            raise ValidationError(f"File size exceeds 1GB limit (file: {file.name})")
        return file


class MultipleFileUploadForm(forms.Form):
    files = MultipleFileField(
        label='Select files (max 1GB each)',
        help_text='Maximum file size: 1GB per file',
        required=True
    )
    password_protect = forms.BooleanField(required=False, label='Password protect')
    password = forms.CharField(required=False, widget=forms.PasswordInput, label='Password') # 🔑 A text field for entering the password, only used if password protection is turned on
    max_downloads = forms.IntegerField(required=False, min_value=0, initial=0, help_text='0 means unlimited')

    def clean(self):
        cleaned_data = super().clean()
        files = cleaned_data.get('files', []) # Get the list of uploaded files

        # Total size check
        total_size = sum(f.size for f in files if hasattr(f, 'size'))
        max_total_size = 1024 * 1024 * 1024  # 1GB total
        if total_size > max_total_size:
            raise ValidationError("Total upload size exceeds 1GB limit")

        # Password validation
        if cleaned_data.get('password_protect'):
            pwd = cleaned_data.get('password')
            if not pwd:
                raise ValidationError("Password protection enabled, but no password provided.")

        # Max downloads non-negative handled by field
        return cleaned_data

    def save(self):
        uploaded_file = UploadedFile.objects.create()
        total_size = 0
        max_size = 1024 * 1024 * 1024  # 1GB

        # Save files
        for file in self.cleaned_data['files']:
            if file.size > max_size:
                uploaded_file.delete()
                raise ValidationError(f"File {file.name} exceeds 1GB limit")

            FileItem.objects.create(
                file=file,
                uploaded_file=uploaded_file,
                original_name=file.name,
                size=file.size
            )
            total_size += file.size

            if total_size > max_size:
                uploaded_file.delete()
                raise ValidationError("Total upload size exceeded 1GB limit")

        # Create ZIP if multiple
        if uploaded_file.files.count() > 1:
            uploaded_file.create_zip()

        # Password and limits
        if self.cleaned_data.get('password_protect'):
            uploaded_file.set_password(self.cleaned_data.get('password'))
        else:
            uploaded_file.set_password(None)

        md = self.cleaned_data.get('max_downloads') or 0
        uploaded_file.max_downloads = md if md >= 0 else 0

        # Expiry 48 hours
        uploaded_file.set_expiry(hours=48)
        uploaded_file.save()
        return uploaded_file
