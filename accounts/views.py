import logging
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg
from django.shortcuts import render, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone, translation
from django.utils.translation import gettext as _
from django.views.generic import FormView, TemplateView, View
from core.services import safe_next
from recommendations.services import recommend_for
from .forms import RegisterForm, EmailCodeForm, UserEditForm, ProfileEditForm, StyledPasswordChangeForm, StyledSetPasswordForm, StyledPasswordResetForm
from .models import User, UserProfile, EmailCode
from .services import send_email_code

logger = logging.getLogger(__name__)


class RegisterView(FormView):
    form_class = RegisterForm
    template_name = 'accounts/register.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        try:
            send_email_code(user)
        except Exception:
            logger.exception('email code send failed')
            user.delete()
            form.add_error(None, _('Не удалось отправить письмо с кодом. Проверьте email и попробуйте ещё раз.'))
            return self.form_invalid(form)
        return start_verification(self.request, user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['next'] = safe_next(self.request, '')
        return context


def start_verification(request, user):
    request.session['verify_user_id'] = user.pk
    request.session['verify_next'] = safe_next(request)
    messages.info(request, _('Мы отправили 6-значный код на %(email)s') % {'email': user.email})
    return redirect('verify_email')


def use_email_code(user, code):
    record = EmailCode.objects.filter(user=user).first()
    if not record or record.is_expired():
        return _('Код истёк. Отправьте новый код.')
    if record.attempts >= EmailCode.MAX_ATTEMPTS:
        return _('Слишком много неверных попыток. Отправьте новый код.')
    if not record.check_code(code):
        record.attempts += 1
        record.save(update_fields=['attempts'])
        return _('Неверный код')
    record.delete()
    return None


class PendingUserMixin:

    def dispatch(self, request, *args, **kwargs):
        self.pending = User.objects.filter(pk=request.session.get('verify_user_id'), is_active=False).first()
        if not self.pending:
            return redirect('register')
        return super().dispatch(request, *args, **kwargs)


class VerifyEmailView(PendingUserMixin, FormView):
    form_class = EmailCodeForm
    template_name = 'accounts/verify_email.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['email'] = self.pending.email
        return context

    def form_valid(self, form):
        error = use_email_code(self.pending, form.cleaned_data['code'])
        if error:
            form.add_error('code', error)
            return self.form_invalid(form)
        user = self.pending
        user.is_active = True
        user.save(update_fields=['is_active'])
        login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')
        next_url = self.request.session.pop('verify_next', 'home')
        self.request.session.pop('verify_user_id', None)
        messages.success(self.request, _('Email подтверждён. Добро пожаловать в KINORA!'))
        return redirect(next_url)


class ResendCodeView(PendingUserMixin, View):

    def post(self, request):
        record = EmailCode.objects.filter(user=self.pending).first()
        if record and not record.can_resend():
            messages.error(request, _('Новый код можно запросить через 30 секунд.'))
            return redirect('verify_email')
        try:
            send_email_code(self.pending)
        except Exception:
            logger.exception('email code send failed')
            messages.error(request, _('Не удалось отправить письмо. Попробуйте позже.'))
            return redirect('verify_email')
        messages.info(request, _('Новый код отправлен на %(email)s') % {'email': self.pending.email})
        return redirect('verify_email')


class LoginView(View):
    template_name = 'accounts/login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect(safe_next(request))
        return render(request, self.template_name, {'next': safe_next(request, '')})

    def post(self, request):
        if request.user.is_authenticated:
            return redirect(safe_next(request))
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        account = User.objects.filter(email__iexact=email).first()
        if account and not account.is_active and account.check_password(password) and not account.last_login:
            try:
                send_email_code(account)
            except Exception:
                logger.exception('email code send failed')
                return render(request, self.template_name, {'error': _('Не удалось отправить письмо с кодом. Попробуйте позже.'), 'email': email, 'next': safe_next(request, '')})
            return start_verification(request, account)
        user = authenticate(request, username=account.username if account else email, password=password)
        if not user:
            return render(request, self.template_name, {'error': _('Неверный email или пароль'), 'email': email, 'next': safe_next(request, '')})
        login(request, user)
        if not request.POST.get('remember_me'):
            request.session.set_expiry(0)
        return redirect(safe_next(request))


class LogoutView(View):

    def post(self, request):
        logout(request)
        return redirect('home')


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        UserProfile.objects.get_or_create(user=user)
        context.update({
            'favorite_movies': user.favorite_movies.filter(movie__is_deleted=False).select_related('movie').prefetch_related('movie__genres')[:12],
            'favorite_cinemas': user.favorite_cinemas.select_related('cinema'),
            'watchlist': user.watchlist.filter(movie__is_deleted=False).select_related('movie').prefetch_related('movie__genres')[:12],
            'history': user.view_history.filter(movie__is_deleted=False).select_related('movie')[:12],
            'booking_redirects': user.booking_redirects.select_related('cinema', 'showtime__movie')[:20],
            'trailer_views': user.trailer_views.filter(movie__is_deleted=False).select_related('movie')[:12],
            'movie_reviews': user.movie_reviews.select_related('movie'),
            'cinema_reviews': user.cinema_reviews.select_related('cinema', 'hall'),
            'ratings': user.movie_reviews.aggregate(avg=Avg('rating')),
            'recommended': recommend_for(user, limit=6),
            'notifications': user.notifications.all()[:5],
        })
        return context


class ProfileEditView(LoginRequiredMixin, View):
    template_name = 'accounts/profile_edit.html'

    def get_forms(self, request):
        profile, _created = UserProfile.objects.get_or_create(user=request.user)
        data = request.POST if request.method == 'POST' else None
        files = request.FILES if request.method == 'POST' else None
        return UserEditForm(data, instance=request.user), ProfileEditForm(data, files, instance=profile)

    def get(self, request):
        user_form, profile_form = self.get_forms(request)
        return render(request, self.template_name, {'user_form': user_form, 'profile_form': profile_form})

    def post(self, request):
        user_form, profile_form = self.get_forms(request)
        if not (user_form.is_valid() and profile_form.is_valid()):
            return render(request, self.template_name, {'user_form': user_form, 'profile_form': profile_form})
        user_form.save()
        profile = profile_form.save()
        translation.activate(profile.language)
        messages.success(request, _('Профиль обновлён'))
        response = redirect('profile')
        response.set_cookie(settings.LANGUAGE_COOKIE_NAME, profile.language, max_age=60 * 60 * 24 * 365, samesite='Lax')
        response.set_cookie('theme', profile.theme, max_age=60 * 60 * 24 * 365, samesite='Lax')
        return response


class ChangePasswordView(LoginRequiredMixin, FormView):
    form_class = StyledPasswordChangeForm
    template_name = 'accounts/change_password.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = form.save()
        update_session_auth_hash(self.request, user)
        messages.success(self.request, _('Пароль изменён'))
        return redirect('profile')


class PasswordCodeSendView(LoginRequiredMixin, View):

    def post(self, request):
        try:
            send_email_code(request.user)
        except Exception:
            logger.exception('email code send failed')
            messages.error(request, _('Не удалось отправить письмо. Попробуйте позже.'))
            return redirect('change_password')
        messages.info(request, _('Мы отправили 6-значный код на %(email)s') % {'email': request.user.email})
        return redirect('password_code_verify')


class PasswordCodeVerifyView(LoginRequiredMixin, FormView):
    form_class = EmailCodeForm
    template_name = 'accounts/password_code.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({'email': self.request.user.email, 'action_url': reverse('password_code_verify'),
                        'resend_url': reverse('password_code_resend'), 'cancel_url': reverse('change_password')})
        return context

    def form_valid(self, form):
        error = use_email_code(self.request.user, form.cleaned_data['code'])
        if error:
            form.add_error('code', error)
            return self.form_invalid(form)
        self.request.session['password_code_ok'] = {'user': self.request.user.pk, 'at': timezone.now().timestamp()}
        return redirect('password_new')


class PasswordCodeResendView(LoginRequiredMixin, View):

    def post(self, request):
        record = EmailCode.objects.filter(user=request.user).first()
        if record and not record.can_resend():
            messages.error(request, _('Новый код можно запросить через 30 секунд.'))
            return redirect('password_code_verify')
        try:
            send_email_code(request.user)
        except Exception:
            logger.exception('email code send failed')
            messages.error(request, _('Не удалось отправить письмо. Попробуйте позже.'))
            return redirect('password_code_verify')
        messages.info(request, _('Новый код отправлен на %(email)s') % {'email': request.user.email})
        return redirect('password_code_verify')


class PasswordNewView(LoginRequiredMixin, FormView):
    form_class = StyledSetPasswordForm
    template_name = 'accounts/password_new.html'
    session_key = 'password_code_ok'
    extra_context = {'action_url': reverse_lazy('password_new'), 'cancel_url': reverse_lazy('profile')}

    def dispatch(self, request, *args, **kwargs):
        passed = request.session.get(self.session_key) or {}
        fresh = timezone.now().timestamp() - passed.get('at', 0) < EmailCode.LIFETIME_MINUTES * 60
        if request.user.is_authenticated and not (passed.get('user') == request.user.pk and fresh):
            request.session.pop(self.session_key, None)
            return redirect('change_password')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        user = form.save()
        update_session_auth_hash(self.request, user)
        self.request.session.pop(self.session_key, None)
        messages.success(self.request, _('Пароль изменён'))
        return redirect('profile')


class ForgotPasswordView(FormView):
    form_class = StyledPasswordResetForm
    template_name = 'accounts/password_reset_form.html'

    def form_valid(self, form):
        email = form.cleaned_data['email'].strip().lower()
        user = next(iter(form.get_users(email)), None)
        if user:
            try:
                send_email_code(user)
            except Exception:
                logger.exception('email code send failed')
                form.add_error(None, _('Не удалось отправить письмо. Попробуйте позже.'))
                return self.form_invalid(form)
        self.request.session['reset_email'] = email
        self.request.session.pop('reset_ok', None)
        messages.info(self.request, _('Если такой email зарегистрирован, мы отправили на него 6-значный код'))
        return redirect('password_reset_code')


class ResetUserMixin:

    def dispatch(self, request, *args, **kwargs):
        self.reset_email = request.session.get('reset_email')
        if not self.reset_email:
            return redirect('password_reset')
        self.reset_user = User.objects.filter(email__iexact=self.reset_email, is_active=True).first()
        return super().dispatch(request, *args, **kwargs)


class ResetCodeView(ResetUserMixin, FormView):
    form_class = EmailCodeForm
    template_name = 'accounts/password_code.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({'email': self.reset_email, 'action_url': reverse('password_reset_code'),
                        'resend_url': reverse('password_reset_resend'), 'cancel_url': reverse('login')})
        return context

    def form_valid(self, form):
        error = use_email_code(self.reset_user, form.cleaned_data['code']) if self.reset_user else _('Неверный код')
        if error:
            form.add_error('code', error)
            return self.form_invalid(form)
        self.request.session['reset_ok'] = {'user': self.reset_user.pk, 'at': timezone.now().timestamp()}
        return redirect('password_reset_new')


class ResetResendView(ResetUserMixin, View):

    def post(self, request):
        if self.reset_user:
            record = EmailCode.objects.filter(user=self.reset_user).first()
            if record and not record.can_resend():
                messages.error(request, _('Новый код можно запросить через 30 секунд.'))
                return redirect('password_reset_code')
            try:
                send_email_code(self.reset_user)
            except Exception:
                logger.exception('email code send failed')
                messages.error(request, _('Не удалось отправить письмо. Попробуйте позже.'))
                return redirect('password_reset_code')
        messages.info(request, _('Новый код отправлен на %(email)s') % {'email': self.reset_email})
        return redirect('password_reset_code')


class ResetNewView(FormView):
    form_class = StyledSetPasswordForm
    template_name = 'accounts/password_new.html'
    extra_context = {'action_url': reverse_lazy('password_reset_new'), 'cancel_url': reverse_lazy('login')}

    def dispatch(self, request, *args, **kwargs):
        passed = request.session.get('reset_ok') or {}
        fresh = timezone.now().timestamp() - passed.get('at', 0) < EmailCode.LIFETIME_MINUTES * 60
        self.reset_user = User.objects.filter(pk=passed.get('user'), is_active=True).first() if fresh else None
        if not self.reset_user:
            request.session.pop('reset_ok', None)
            return redirect('password_reset')
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.reset_user
        return kwargs

    def form_valid(self, form):
        user = form.save()
        self.request.session.pop('reset_ok', None)
        self.request.session.pop('reset_email', None)
        login(self.request, user, backend='django.contrib.auth.backends.ModelBackend')
        messages.success(self.request, _('Пароль изменён'))
        return redirect('home')
