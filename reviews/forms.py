from django import forms
from django.utils.translation import gettext_lazy as _
from core.forms import FormStyleMixin
from .models import MovieReview, CinemaReview

RATING_CHOICES = [(i, str(i)) for i in range(1, 11)]


def check_rating(value):
    if value is not None and not 1 <= value <= 10:
        raise forms.ValidationError(_('Оценка должна быть от 1 до 10'))
    return value


class MovieReviewForm(FormStyleMixin, forms.ModelForm):
    class Meta:
        model = MovieReview
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.Select(choices=RATING_CHOICES),
            'text': forms.Textarea(attrs={'rows': 4, 'placeholder': _('Ваши впечатления о фильме...')}),
        }

    def clean_rating(self):
        return check_rating(self.cleaned_data['rating'])


class CinemaReviewForm(FormStyleMixin, forms.ModelForm):
    class Meta:
        model = CinemaReview
        fields = ['rating', 'hall', 'comfort', 'text']
        widgets = {
            'rating': forms.Select(choices=RATING_CHOICES),
            'comfort': forms.Select(choices=[('', '—')] + RATING_CHOICES),
            'text': forms.Textarea(attrs={'rows': 4, 'placeholder': _('Как вам кинотеатр?')}),
        }

    def __init__(self, *args, cinema=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['hall'].queryset = cinema.halls.all() if cinema else self.fields['hall'].queryset.none()
        self.fields['hall'].required = False

    def clean_rating(self):
        return check_rating(self.cleaned_data['rating'])

    def clean_comfort(self):
        return check_rating(self.cleaned_data.get('comfort'))
