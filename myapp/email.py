import os
import ssl
import smtplib
import mimetypes
from datetime import datetime
from email.utils import formataddr
from email.message import EmailMessage
from django.template.loader import render_to_string
from My_portfolio.settings import SMTP_SENDER_EMAIL, SMTP_SENDER_LOGIN, SMTP_SENDER_NAME, SMTP_SENDER_PASSWORD


def email_send(subject, template, recipient, context, cc_email=None, bcc_email=None, payload=None, attachments=None):
    try:
        msg_html = render_to_string(template, context)
        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = formataddr((SMTP_SENDER_NAME, SMTP_SENDER_EMAIL))

        if isinstance(recipient, (list, tuple)):
            msg['To'] = ', '.join(recipient)
        else:
            msg['To'] = recipient


        if cc_email:
            cc_list = [cc_email]
            msg['CC'] = ', '.join(cc_list)

        bcc_list = ['moneyballalgos@gmail.com']
        if bcc_email:
            bcc_list.extend(list(bcc_email))
        msg['BCC'] = ', '.join(bcc_list)

        args = {
            'from_email': SMTP_SENDER_EMAIL,
            'email_sent_time': datetime.now().isoformat(),
            'subject': subject
        }
        if payload:
            args.update(payload)

        msg['custom_args'] = str(args)
        msg.set_content(msg_html, subtype='html')

        # -----------------------------
        # Attachment handling
        # -----------------------------
        if attachments:
            if not isinstance(attachments, (list, tuple)):
                attachments = [attachments]

            for attachment in attachments:

                # Dictionary format:
                # {
                #   'filename': 'report.pdf',
                #   'content': file_bytes,
                #   'content_type': 'application/pdf'
                # }
                if isinstance(attachment, dict):
                    filename = attachment['filename']
                    content = attachment['content']
                    content_type = attachment.get('content_type')

                    if not content_type:
                        content_type, _ = mimetypes.guess_type(filename)

                    if not content_type:
                        content_type = 'application/octet-stream'

                    maintype, subtype = content_type.split('/', 1)

                    msg.add_attachment(
                        content,
                        maintype=maintype,
                        subtype=subtype,
                        filename=filename
                    )

                # File path format
                elif isinstance(attachment, (str, os.PathLike)):
                    filepath = os.fspath(attachment)
                    filename = os.path.basename(filepath)

                    content_type, _ = mimetypes.guess_type(filepath)
                    if not content_type:
                        content_type = 'application/octet-stream'

                    maintype, subtype = content_type.split('/', 1)

                    with open(filepath, 'rb') as f:
                        msg.add_attachment(
                            f.read(),
                            maintype=maintype,
                            subtype=subtype,
                            filename=filename
                        )

                # File object format (Django FileField or file-like object)
                else:
                    filename = getattr(attachment, 'name', 'attachment')
                    filename = os.path.basename(filename)

                    content = attachment.read()

                    content_type, _ = mimetypes.guess_type(filename)
                    if not content_type:
                        content_type = 'application/octet-stream'

                    maintype, subtype = content_type.split('/', 1)

                    msg.add_attachment(
                        content,
                        maintype=maintype,
                        subtype=subtype,
                        filename=filename
                    )

        # -----------------------------
        # SMTP sending
        # -----------------------------
        ssl_context = ssl.create_default_context()
        with smtplib.SMTP('smtp-relay.brevo.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls(context=ssl_context)
            smtp.login(SMTP_SENDER_LOGIN, SMTP_SENDER_PASSWORD)
            smtp.send_message(msg)

        status = True
    except Exception as e:
        print(f"SMTP send email Error: {subject} : {e}")
        print(f"SMTP: Additional Details: FROM_EMAIL: {SMTP_SENDER_NAME} : TO_EMAIL: {recipient} : CC_EMAIL: {cc_email} : BCC_EMAIL: {bcc_email} : PAYLOAD: {payload}")
        status = False

    return status