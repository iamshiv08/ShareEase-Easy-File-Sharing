# uploader/views.py
import qrcode
import io
import base64
import os
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, Http404
from django.core.files.storage import default_storage # used to handle file reading/storage
from django.urls import reverse # generates a URL by name
from django.db.models import F # lets you increment fields in the DB directly
from .forms import MultipleFileUploadForm
from .models import UploadedFile


def _cleanup_if_expired(uploaded_file: UploadedFile):
    if uploaded_file.is_expired:
        uploaded_file.delete()
        raise Http404("This link has expired and files were deleted.")


def home(request):
    if request.method == 'POST':
        form = MultipleFileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.save()
            return redirect('download_page', code=uploaded_file.download_code)
    else:
        form = MultipleFileUploadForm()

    return render(request, 'uploader/home.html', {'form': form})


def download_page(request, code):
    uploaded_file = get_object_or_404(UploadedFile, download_code=code)

    # Expiry check
    _cleanup_if_expired(uploaded_file)

    # Handle password prompt/verification
    password_required = uploaded_file.is_password_protected
    password_ok = False

    # Check session cache for this code
    session_key = f'pf_ok_{code}' # If password is entered and correct, store it in the session so the user doesn't have to re-enter
    if not password_required:
        password_ok = True
    elif request.session.get(session_key):
        password_ok = True
    elif request.method == 'POST' and 'password' in request.POST:
        pwd = request.POST.get('password', '')
        if uploaded_file.check_password(pwd):
            password_ok = True
            request.session[session_key] = True
        else:
            password_ok = False

    # Render password form if required and not satisfied
    if password_required and not password_ok:
        return render(request, 'uploader/password_gate.html', {
            'code': code,
            'error': request.method == 'POST',
        })

    files = uploaded_file.files.all()

    # Generate QR code for sharing
    download_url = request.build_absolute_uri(reverse('download_page', args=[code])) # Full URL to the download page
    qr = qrcode.make(
        download_url,
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )

    buffer = io.BytesIO() # Converts the QR code into a base64-encoded image that can be shown in HTML
    qr.save(buffer, format="PNG")
    qr_code = base64.b64encode(buffer.getvalue()).decode() # Decode to convert bytes to string

    # Determine availability based on download limit
    limit_reached = uploaded_file.max_downloads > 0 and uploaded_file.download_count >= uploaded_file.max_downloads

    context = {
        'uploaded_file': uploaded_file,
        'files': files,
        'qr_code': qr_code,
        'download_url': download_url,
        'has_multiple': files.count() > 1,
        'limit_reached': limit_reached,
    }

    return render(request, 'uploader/download_page.html', context)


def _prepare_file_response(file_path, file_name):
    if not default_storage.exists(file_path) and not os.path.exists(file_path):
        raise Http404("File not found")

    # Use normal open if file is on local filesystem path
    real_path = file_path if os.path.exists(file_path) else default_storage.path(file_path)
    with open(real_path, 'rb') as f: # reads the file in binary mode
        response = HttpResponse(f.read(), content_type="application/octet-stream") # application/octet-stream is a generic binary file type,don't try to open it, just download it
        response['Content-Disposition'] = f'attachment; filename="{file_name}"'
        return response


def download_file(request, code, file_id=None):
    uploaded_file = get_object_or_404(UploadedFile, download_code=code)

    # Expiry check
    _cleanup_if_expired(uploaded_file)

    # Password gate
    if uploaded_file.is_password_protected and not request.session.get(f'pf_ok_{code}', False):
        # If someone hits direct download URL without passing password gate
        return redirect('download_page', code=code)

    # Download limit check
    if uploaded_file.max_downloads > 0 and uploaded_file.download_count >= uploaded_file.max_downloads:
        return render(request, 'uploader/limit_reached.html', {'uploaded_file': uploaded_file}, status=403)

    # Determine file to download
    if file_id:
        file_item = get_object_or_404(uploaded_file.files, id=file_id)
        file_path = file_item.file.path
        file_name = file_item.original_name
    elif uploaded_file.files.count() > 1 and uploaded_file.zip_file:
        file_path = uploaded_file.zip_file.path
        file_name = f"download_{code}.zip"
    else:
        file_item = uploaded_file.files.first()
        if not file_item:
            raise Http404("No file found")
        file_path = file_item.file.path
        file_name = file_item.original_name

    # Serve file
    response = _prepare_file_response(file_path, file_name)

    # Increment download count atomically after successful response creation
    UploadedFile.objects.filter(pk=uploaded_file.pk).update(download_count=F('download_count') + 1) # This increments the download count in the database without needing to load the object into memory
    return response
