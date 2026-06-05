from django import forms
from django.forms import modelformset_factory
from .models import Task, Submission, TestCase


class TaskForm(forms.ModelForm):
    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher:
            from Groups.models import Group
            self.fields['group'].queryset = Group.objects.filter(teacher=teacher)
        for name, field in self.fields.items():
            if name == 'auto_grade':
                field.widget.attrs['class'] = 'form-check-input'
            elif name == 'allow_resubmit':
                field.widget.attrs['class'] = 'form-check-input'
            elif name in ('group', 'subject'):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Task
        fields = ('title', 'description', 'subject', 'group', 'deadline', 'max_score', 'allow_resubmit', 'auto_grade')
        widgets = {
            'deadline': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
            'description': forms.Textarea(attrs={'rows': 5}),
        }


class TestCaseForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = TestCase
        fields = ('input_data', 'expected_output', 'order')
        widgets = {
            'input_data': forms.Textarea(attrs={'rows': 2}),
            'expected_output': forms.Textarea(attrs={'rows': 2}),
        }


TestCaseFormSet = modelformset_factory(TestCase, form=TestCaseForm, extra=1, can_delete=True)


class SubmissionForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Submission
        fields = ('description', 'code', 'file')
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'code': forms.Textarea(attrs={'rows': 12, 'style': 'font-family: monospace;'}),
        }


class SubmissionReviewForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name == 'status':
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

    class Meta:
        model = Submission
        fields = ('status', 'score', 'feedback')
        widgets = {
            'feedback': forms.Textarea(attrs={'rows': 4}),
        }
