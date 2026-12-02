from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, get_object_or_404
from django.utils.translation import gettext as _
from django.views.generic import CreateView, UpdateView, DeleteView
from cinemas.models import Cinema
from movies.models import Movie
from .forms import MovieReviewForm, CinemaReviewForm
from .models import MovieReview, CinemaReview


class MovieReviewCreateView(LoginRequiredMixin, CreateView):
    form_class = MovieReviewForm
    template_name = 'reviews/review_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.movie = get_object_or_404(Movie, slug=kwargs['slug'])
        if request.user.is_authenticated:
            review = MovieReview.objects.filter(movie=self.movie, author=request.user).first()
            if review:
                messages.info(request, _('Вы уже оценили этот фильм — можно изменить отзыв'))
                return redirect('reviews:movie_edit', pk=review.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['movie'] = self.movie
        return context

    def form_valid(self, form):
        form.instance.movie = self.movie
        form.instance.author = self.request.user
        form.save()
        messages.success(self.request, _('Спасибо за отзыв!'))
        return redirect('movies:detail', slug=self.movie.slug)


class MovieReviewUpdateView(LoginRequiredMixin, UpdateView):
    form_class = MovieReviewForm
    template_name = 'reviews/review_form.html'
    context_object_name = 'review'

    def get_queryset(self):
        return MovieReview.objects.select_related('movie').filter(author=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['movie'] = self.object.movie
        return context

    def form_valid(self, form):
        form.save()
        messages.success(self.request, _('Отзыв обновлён'))
        return redirect('movies:detail', slug=self.object.movie.slug)


class MovieReviewDeleteView(LoginRequiredMixin, DeleteView):
    template_name = 'reviews/review_confirm_delete.html'
    context_object_name = 'review'

    def get_queryset(self):
        return MovieReview.objects.select_related('movie').filter(author=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['movie'] = self.object.movie
        return context

    def form_valid(self, form):
        slug = self.object.movie.slug
        self.object.delete()
        messages.success(self.request, _('Отзыв удалён'))
        return redirect('movies:detail', slug=slug)


class CinemaReviewCreateView(LoginRequiredMixin, CreateView):
    form_class = CinemaReviewForm
    template_name = 'reviews/review_form.html'

    def dispatch(self, request, *args, **kwargs):
        self.cinema = get_object_or_404(Cinema, slug=kwargs['slug'])
        if request.user.is_authenticated:
            review = CinemaReview.objects.filter(cinema=self.cinema, author=request.user).first()
            if review:
                messages.info(request, _('Вы уже оценили этот кинотеатр — можно изменить отзыв'))
                return redirect('reviews:cinema_edit', pk=review.pk)
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['cinema'] = self.cinema
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cinema'] = self.cinema
        return context

    def form_valid(self, form):
        form.instance.cinema = self.cinema
        form.instance.author = self.request.user
        form.save()
        messages.success(self.request, _('Спасибо за отзыв!'))
        return redirect('cinemas:detail', slug=self.cinema.slug)


class CinemaReviewUpdateView(LoginRequiredMixin, UpdateView):
    form_class = CinemaReviewForm
    template_name = 'reviews/review_form.html'
    context_object_name = 'review'

    def get_queryset(self):
        return CinemaReview.objects.select_related('cinema').filter(author=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['cinema'] = self.object.cinema
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cinema'] = self.object.cinema
        return context

    def form_valid(self, form):
        form.save()
        messages.success(self.request, _('Отзыв обновлён'))
        return redirect('cinemas:detail', slug=self.object.cinema.slug)


class CinemaReviewDeleteView(LoginRequiredMixin, DeleteView):
    template_name = 'reviews/review_confirm_delete.html'
    context_object_name = 'review'

    def get_queryset(self):
        return CinemaReview.objects.select_related('cinema').filter(author=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['cinema'] = self.object.cinema
        return context

    def form_valid(self, form):
        slug = self.object.cinema.slug
        self.object.delete()
        messages.success(self.request, _('Отзыв удалён'))
        return redirect('cinemas:detail', slug=slug)
