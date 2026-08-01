from django import forms
from datetime import date, timedelta
from .models import BorrowRecord


class BorrowForm(forms.ModelForm):
    class Meta:
        model = BorrowRecord
        fields = ['borrow_date', 'return_date']
        widgets = {
            'borrow_date': forms.DateInput(attrs={'type': 'date'}),
            'return_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['borrow_date'].initial = date.today()
        self.fields['return_date'].initial = date.today() + timedelta(days=14)