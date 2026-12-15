"""Accounts: log in / sign up / log out, account settings, saved spots and "My reviews"."""
import logging
import secrets
from datetime import timedelta
from smtplib import SMTPException

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.decorators import login_required
from django.db.models import Avg, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import AccountForm, EmailVerificationForm, LoginForm, SignupForm, StyledPasswordChangeForm
from .models import Amenity, Bookmark, EmailVerification, MoodCheckIn, Profile, Spot
from .roles import get_profile, landing_url, role_of
from .email_notifications import send_owner_request_received, send_signup_verification_email


logger = logging.getLogger(__name__)
User = get_user_model()
OTP_EXPIRY = timedelta(minutes=5)
OTP_RESEND_COOLDOWN = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5
PENDING_VERIFICATION_SESSION_KEY = 'pending_email_verification_user_id'
PENDING_VERIFICATION_NEXT_SESSION_KEY = 'pending_email_verification_next'


def _checkin_period():
    return MoodCheckIn.AM if timezone.localtime().hour < 12 else MoodCheckIn.PM


def _checkin_url(user):
    if role_of(user) != Profile.STUDENT:
        return None
    today, period = timezone.localdate(), _checkin_period()
    if MoodCheckIn.objects.filter(user=user, date=today, period=period).exists():
        return None
    return redirect('mood_checkin')


def _safe_next(request):
    nxt = request.POST.get('next') or request.GET.get('next') or ''
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()},
                                               require_https=request.is_secure()):
        return nxt
    return ''


def _hero(name):
    spot = Spot.objects.filter(name=name).first()
    return spot.image_src if spot else ''


# --------------------------------------------------------------------------- log in / out / sign up

def login_view(request):
    if request.user.is_authenticated:
        return redirect(_safe_next(request) or landing_url(request.user))
    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.user
        login(request, user)
        if not form.cleaned_data.get('remember'):
            request.session.set_expiry(0)          # log out when the browser closes
        messages.success(request, f'Welcome back, {user.first_name or user.email}!')
        checkin = _checkin_url(user)
        return checkin or redirect(_safe_next(request) or landing_url(user))
    return render(request, 'accounts/login.html', {
        'form': form, 'next': _safe_next(request), 'hero_photo': _hero('Paseo del Mar'),
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You are logged out. See you at the next tambayan!')
    return redirect('home')


def signup_view(request):
    if request.user.is_authenticated:
        return redirect(landing_url(request.user))
    form = SignupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        request.session[PENDING_VERIFICATION_SESSION_KEY] = user.pk
        request.session[PENDING_VERIFICATION_NEXT_SESSION_KEY] = _safe_next(request)
        verification, code = _issue_email_verification(
            user, wants_owner=form.cleaned_data.get('wants_owner', False),
        )
        try:
            _send_verification_code(request, user, code)
        except (OSError, SMTPException):
            logger.exception('Could not send signup verification email for user %s', user.pk)
            verification.sent_at = timezone.now() - OTP_RESEND_COOLDOWN
            verification.save(update_fields=['sent_at'])
            messages.error(request, 'We could not send your verification email. Please try sending a new code.')
        else:
            messages.success(request, 'We sent a 6-digit verification code to your email address.')
        return redirect('verify_email')
    return render(request, 'accounts/signup.html', {
        'form': form, 'next': _safe_next(request), 'hero_photo': _hero('Dennis Coffee Garden'),
    })


def _issue_email_verification(user, wants_owner=False):
    code = f'{secrets.randbelow(1_000_000):06d}'
    now = timezone.now()
    verification, _ = EmailVerification.objects.update_or_create(
        user=user,
        defaults={
            'code_hash': make_password(code),
            'expires_at': now + OTP_EXPIRY,
            'sent_at': now,
            'attempts': 0,
            'wants_owner': wants_owner,
        },
    )
    return verification, code


def _send_verification_code(request, user, code):
    send_signup_verification_email(user, code, request)


def verify_email(request):
    user_id = request.session.get(PENDING_VERIFICATION_SESSION_KEY)
    user = User.objects.filter(pk=user_id, is_active=False).first() if user_id else None
    if user is None:
        request.session.pop(PENDING_VERIFICATION_SESSION_KEY, None)
        request.session.pop(PENDING_VERIFICATION_NEXT_SESSION_KEY, None)
        messages.info(request, 'Create an account first to verify an email address.')
        return redirect('signup')

    verification = EmailVerification.objects.filter(user=user).first()
    if verification is None:
        messages.error(request, 'No active verification code was found. Please sign up again.')
        return redirect('signup')

    form = EmailVerificationForm(request.POST or None)
    if request.method == 'POST' and request.POST.get('action') == 'resend':
        now = timezone.now()
        available_at = verification.sent_at + OTP_RESEND_COOLDOWN
        if now < available_at:
            wait_seconds = max(1, int((available_at - now).total_seconds()))
            messages.error(request, f'Please wait {wait_seconds} seconds before requesting another code.')
        else:
            verification, code = _issue_email_verification(user, verification.wants_owner)
            try:
                _send_verification_code(request, user, code)
            except (OSError, SMTPException):
                logger.exception('Could not resend signup verification email for user %s', user.pk)
                verification.sent_at = timezone.now() - OTP_RESEND_COOLDOWN
                verification.save(update_fields=['sent_at'])
                messages.error(request, 'We could not send your verification email. Please try again.')
            else:
                messages.success(request, 'A new verification code was sent. It expires in 5 minutes.')
        return redirect('verify_email')

    if request.method == 'POST' and form.is_valid():
        now = timezone.now()
        if verification.attempts >= OTP_MAX_ATTEMPTS:
            form.add_error('code', 'Too many incorrect attempts. Request a new code to continue.')
        elif now >= verification.expires_at:
            form.add_error('code', 'That code has expired. Request a new code to continue.')
        elif check_password(form.cleaned_data['code'], verification.code_hash):
            user.is_active = True
            user.save(update_fields=['is_active'])
            wants_owner = verification.wants_owner
            verification.delete()
            request.session.pop(PENDING_VERIFICATION_SESSION_KEY, None)
            next_url = request.session.pop(PENDING_VERIFICATION_NEXT_SESSION_KEY, '')
            if wants_owner:
                profile = get_profile(user)
                profile.owner_requested_at = now
                profile.save(update_fields=['owner_requested_at'])
                send_owner_request_received(user)
            login(request, user, backend='core.backends.EmailBackend')
            messages.success(request, f'Your email is verified. Welcome to Anda Tayo, {user.first_name}!')
            return _checkin_url(user) or redirect(next_url or landing_url(user))
        else:
            verification.attempts += 1
            verification.save(update_fields=['attempts'])
            remaining = OTP_MAX_ATTEMPTS - verification.attempts
            if remaining:
                form.add_error('code', f'That code is incorrect. You have {remaining} attempt(s) left.')
            else:
                form.add_error('code', 'Too many incorrect attempts. Request a new code to continue.')

    return render(request, 'accounts/verify_email.html', {
        'form': form,
        'email': user.email,
    })

@login_required
def mood_checkin(request):
    user = request.user
    if role_of(user) != Profile.STUDENT:
        return redirect(landing_url(user))
    today, period = timezone.localdate(), _checkin_period()
    existing = MoodCheckIn.objects.filter(user=user, date=today, period=period).first()
    if existing:
        return redirect(f"{reverse('map_explorer')}?checkin={existing.id}")

    amenities = list(Amenity.objects.all())
    errors = {}
    if request.method == 'POST':
        feeling = request.POST.get('feeling', '')
        experience = request.POST.get('experience', '')
        try:
            max_price = int(request.POST.get('max_price', ''))
        except (TypeError, ValueError):
            max_price = -1
        selected = request.POST.getlist('preferences')
        valid_codes = {a.code for a in amenities}
        if feeling not in dict(MoodCheckIn.FEELING_CHOICES):
            errors['feeling'] = 'Choose what feels closest right now.'
        if experience not in dict(MoodCheckIn.EXPERIENCE_CHOICES):
            errors['experience'] = 'Choose the kind of outing you want.'
        if max_price < 0 or max_price > 10000:
            errors['max_price'] = 'Enter a budget between ₱0 and ₱10,000.'
        if any(code not in valid_codes for code in selected):
            errors['preferences'] = 'Choose from the listed preferences.'
        if not errors:
            checkin, created = MoodCheckIn.objects.get_or_create(
                user=user, date=today, period=period,
                defaults={'feeling': feeling, 'experience': experience,
                          'max_price': max_price, 'preferences': selected},
            )
            if created:
                candidates = list(Spot.objects.filter(is_approved=True).select_related('mood').prefetch_related('amenities'))
                previous = set(MoodCheckIn.objects.filter(user=user).exclude(pk=checkin.pk)
                               .order_by('-date', '-created_at').values_list('suggested_spots__id', flat=True)[:100])
                mood_targets = {
                    'calm': ('Deep Focus',), 'energized': ('Barkada Energy',),
                    'curious': ('Aesthetic & Shoots',), 'tired': ('Tipid / Budget',),
                    'social': ('Barkada Energy',),
                }.get(feeling, ())
                category_targets = {
                    'focus': ('study_spot', 'cafe'), 'unwind': ('cafe', 'food_park'),
                    'food': ('restaurant', 'food_park', 'street_food'),
                    'social': ('restaurant', 'food_park', 'cafe'),
                    'explore': ('other', 'street_food', 'food_park'),
                }.get(experience, ())
                def rank(spot):
                    score = 0
                    if spot.mood.name in mood_targets: score += 4
                    if spot.category in category_targets: score += 3
                    if spot.starts_at_price <= max_price: score += 2
                    spot_codes = {a.code for a in spot.amenities.all()}
                    score += 2 * len(spot_codes.intersection(selected))
                    if spot.id in previous: score -= 2
                    if spot.is_top_pick: score += 1
                    return score
                candidates.sort(key=lambda spot: (-rank(spot), spot.name))
                checkin.suggested_spots.set(candidates[:6])
            return redirect(f"{reverse('map_explorer')}?checkin={checkin.id}")
    return render(request, 'accounts/mood_checkin.html', {
        'period': period, 'feeling_choices': MoodCheckIn.FEELING_CHOICES,
        'experience_choices': MoodCheckIn.EXPERIENCE_CHOICES, 'amenities': amenities, 'errors': errors,
    })


# --------------------------------------------------------------------------- account settings

@login_required
def account_view(request):
    profile = get_profile(request.user)
    account_form = AccountForm(request.user)
    password_form = StyledPasswordChangeForm(request.user)

    if request.method == 'POST' and 'save_profile' in request.POST:
        account_form = AccountForm(request.user, request.POST)
        if account_form.is_valid():
            account_form.save()
            messages.success(request, 'Your details were updated.')
            return redirect('account')
    elif request.method == 'POST' and 'change_password' in request.POST:
        password_form = StyledPasswordChangeForm(request.user, request.POST)
        if password_form.is_valid():
            user = password_form.save()
            update_session_auth_hash(request, user)    # stay logged in after changing the password
            messages.success(request, 'Your password was changed.')
            return redirect('account')

    return render(request, 'accounts/account.html', {
        'account_form': account_form, 'password_form': password_form,
        'profile': profile, 'role': role_of(request.user),
    })


@login_required
@require_POST
def request_owner(request):
    profile = get_profile(request.user)
    if role_of(request.user) == Profile.STUDENT and not profile.owner_requested_at:
        profile.owner_requested_at = timezone.now()
        profile.save(update_fields=['owner_requested_at'])
        send_owner_request_received(request.user)
        messages.success(request, 'Request sent! An admin will review it soon.')
    return redirect('account')


# --------------------------------------------------------------------------- saved spots & my reviews

@login_required
def saved_spots(request):
    spots = (Spot.objects.filter(bookmarks__user=request.user, is_approved=True)
             .select_related('mood').prefetch_related('amenities')
             .annotate(avg_rating=Avg('reviews__rating'), review_total=Count('reviews', distinct=True))
             .order_by('-bookmarks__created_at'))
    return render(request, 'accounts/saved.html', {'spots': spots})


@login_required
@require_POST
def toggle_save(request, id):
    spot = get_object_or_404(Spot, id=id, is_approved=True)
    bookmark, created = Bookmark.objects.get_or_create(user=request.user, spot=spot)
    if created:
        messages.success(request, f'Saved "{spot.name}" to your spots.')
    else:
        bookmark.delete()
        messages.success(request, f'Removed "{spot.name}" from your saved spots.')
    nxt = _safe_next(request)
    return redirect(nxt) if nxt else redirect('spot_detail', id=spot.id)


@login_required
def my_reviews(request):
    reviews = request.user.reviews.select_related('spot').order_by('-created_at')
    return render(request, 'accounts/my_reviews.html', {'reviews': reviews})
