from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, get_object_or_404
from django.urls import reverse_lazy
from django.utils.translation import gettext as _
from django.views.generic import UpdateView, View, TemplateView
from core.services import safe_next
from .forms import NotificationSettingsForm
from .models import Notification
from .services import ensure_settings


class NotificationListView(LoginRequiredMixin, TemplateView):
    template_name = 'notifications/list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        notifications = list(self.request.user.notifications.all()[:100])
        unread_ids = [n.pk for n in notifications if not n.is_read]
        Notification.objects.filter(pk__in=unread_ids).update(is_read=True)
        context.update({'notifications': notifications, 'unread_ids': unread_ids})
        return context


class NotificationReadView(LoginRequiredMixin, View):

    def post(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.is_read = True
        notification.save(update_fields=['is_read'])
        url = notification.url
        default = url if url.startswith('/') and not url.startswith('//') else 'notifications:list'
        return redirect(safe_next(request, default))


class NotificationReadAllView(LoginRequiredMixin, View):

    def post(self, request):
        request.user.notifications.filter(is_read=False).update(is_read=True)
        messages.success(request, _('Все уведомления прочитаны'))
        return redirect(safe_next(request, 'notifications:list'))


class NotificationSettingsView(LoginRequiredMixin, UpdateView):
    form_class = NotificationSettingsForm
    template_name = 'notifications/settings.html'
    success_url = reverse_lazy('notifications:settings')

    def get_object(self, queryset=None):
        return ensure_settings(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, _('Настройки уведомлений сохранены'))
        return super().form_valid(form)
