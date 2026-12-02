from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from .services import recommend_for, taste_genres


class RecommendationListView(LoginRequiredMixin, TemplateView):
    template_name = 'recommendations/list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['movies'] = recommend_for(self.request.user, limit=24)
        context['taste_genres'] = taste_genres(self.request.user)
        return context
