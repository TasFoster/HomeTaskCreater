from django import forms
from .models import Exam


class ExamForm(forms.ModelForm):
    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            from Groups.models import Group
            self.fields['group'].queryset = Group.objects.filter(teacher=teacher)
        for name, field in self.fields.items():
            if name in ('group',):
                field.widget.attrs['class'] = 'form-select'
            elif name == 'is_active':
                field.widget.attrs['class'] = 'form-check-input'
            else:
                field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Exam
        fields = ('title', 'description', 'group', 'time_limit', 'max_attempts', 'is_active')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
