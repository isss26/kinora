from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from cinemas.models import Cinema
from .models import Showtime
from .services import upcoming, filter_showtimes, filter_options, FILTER_KEYS


class ShowtimeListView(LoginRequiredMixin, ListView):
    model = Showtime
    template_name = 'showtimes/showtime_list.html'
    context_object_name = 'showtimes'
    paginate_by = 50

    def get_queryset(self):
        self.all_showtimes = upcoming(Showtime.objects.filter(movie__is_deleted=False, cinema__is_active=True))
        return filter_showtimes(self.all_showtimes, self.request.GET).select_related('movie', 'cinema', 'hall')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filters'] = {key: self.request.GET.get(key, '') for key in FILTER_KEYS}
        context['cinemas'] = Cinema.objects.filter(is_active=True)
        context.update(filter_options(self.all_showtimes))
        return context
