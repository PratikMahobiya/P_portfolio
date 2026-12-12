import mimetypes
import threading
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render

from . import forms
from . import models
from .email import email_send


def Index(request):
    return render(request, "index.html")


def Contact(request):
    if request.method != 'POST':
        return redirect('/')

    # Honeypot field to silently drop automated bot submissions
    if request.POST.get('website'):
        return redirect('/')

    c_form = forms.Contact_Form(request.POST, request.FILES)
    if c_form.is_valid():
        name = c_form.cleaned_data.get('Name')
        email = c_form.cleaned_data.get('Email')
        contact = c_form.cleaned_data.get('Contact')
        message = c_form.cleaned_data.get('Message')
        files = request.FILES.getlist('File')
        file_status = len(files)

        now = datetime.now()
        date_str = now.strftime('%Y_%d_%b_%I_%M_%S_%p')
        email_date_str = now.strftime('%d %b %Y, %I:%M %p')

        form_obj = models.Contact_form_model.objects.create(
            Name=name,
            Email=email,
            Contact=contact,
            Message=message,
            Date=date_str,
            File_status=file_status,
        )

        attachments = []
        for data in files:
            attachments.append({
                'filename': data.name,
                'content': data.read(),
                'content_type': getattr(data, 'content_type', None),
            })
            data.seek(0)
            models.File_model.objects.create(U=form_obj, File=data)

        email_context = {
            'name': name,
            'email': email,
            'contact': contact,
            'message': message,
            'date': email_date_str,
        }
        threading.Thread(
            target=email_send,
            kwargs={
                'subject': f"New Enquiry from {name}",
                'template': 'enquiry_email.html',
                'recipient': 'pratikmahobiya20@gmail.com',
                'context': email_context,
                'attachments': attachments or None,
            },
            daemon=True,
        ).start()

        messages.success(request, f"Thank You, {name}. I will get back to you soon.")
        return redirect('/')

    messages.warning(request, 'Please correct the errors in the form.')
    return redirect('/')


def download(request, path):
    media_root = Path(settings.MEDIA_ROOT).resolve()
    file_path = (media_root / path).resolve()

    if not file_path.is_relative_to(media_root) or not file_path.is_file():
        raise Http404("Invalid file path")

    content_type, _ = mimetypes.guess_type(str(file_path))
    response = FileResponse(
        open(file_path, 'rb'),
        content_type=content_type or 'application/octet-stream',
    )
    response['Content-Disposition'] = f'inline; filename="{file_path.name}"'
    return response