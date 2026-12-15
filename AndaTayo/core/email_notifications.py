import logging
from smtplib import SMTPException

from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives, send_mail
from django.template.loader import render_to_string
from django.templatetags.static import static


logger = logging.getLogger(__name__)


def send_signup_verification_email(user, code, request):
    context = {
        'name': user.first_name or 'there',
        'code': code,
        'logo_url': request.build_absolute_uri(static('images/andatayo_logo.svg')),
    }
    email = EmailMultiAlternatives(
        'Verify Your Email Address – Complete Your Registration',
        render_to_string('accounts/emails/signup_verification.txt', context),
        None,
        [user.email],
    )
    email.attach_alternative(
        render_to_string('accounts/emails/signup_verification.html', context),
        'text/html',
    )
    if email.send(fail_silently=False) != 1:
        raise SMTPException('The signup verification email was not sent.')


def _send(subject, message, recipients):
    recipients = sorted({email.strip().lower() for email in recipients if email and email.strip()})
    if not recipients:
        return
    try:
        send_mail(subject, message, None, recipients, fail_silently=False)
    except Exception:
        logger.exception("Could not send email notification to %s", ", ".join(recipients))


def send_welcome_email(user):
    name = user.first_name or 'there'
    _send(
        'Welcome to Anda Tayo',
        f'Hi {name},\n\nYour Anda Tayo account is ready. You can now save spots and share tambayan tales.',
        [user.email],
    )


def send_owner_request_received(user):
    name = user.first_name or 'there'
    _send(
        'Spot Owner request received',
        f'Hi {name},\n\nYour Spot Owner request was received. An admin will review it before you receive owner access.',
        [user.email],
    )

    User = get_user_model()
    admin_emails = list(User.objects.filter(is_staff=True, is_active=True).values_list('email', flat=True))
    _send(
        'New Spot Owner request',
        f'A new Spot Owner request was submitted by {user.get_full_name() or user.email} ({user.email}). '
        'Open the Admin Dashboard approvals page to approve or decline it.',
        admin_emails,
    )


def send_owner_decision_email(user, approved):
    name = user.first_name or 'there'
    subject = 'Spot Owner request approved' if approved else 'Spot Owner request update'
    status = (
        'Congratulations! Your Spot Owner request was approved. You can now manage your own submitted spots.'
        if approved
        else 'Your Spot Owner request was declined. You can continue using Anda Tayo as a student account.'
    )
    _send(subject, f'Hi {name},\n\n{status}', [user.email])


def send_spot_decision_email(spot, approved):
    recipient = spot.submitted_by
    if recipient is None or not recipient.email:
        return

    name = recipient.first_name or 'there'
    if approved:
        subject = f'Spot approved: {spot.name}'
        message = f'Hi {name},\n\n"{spot.name}" was approved and is now visible on Anda Tayo.'
    else:
        subject = f'Spot update: {spot.name}'
        reason = spot.rejection_reason or 'The admin did not provide a reason.'
        message = f'Hi {name},\n\n"{spot.name}" was not approved.\nReason: {reason}'
    _send(subject, message, [recipient.email])
