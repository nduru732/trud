from django import forms
from django.contrib.auth import get_user_model
from .models import Message

User = get_user_model()


class MessageForm(forms.ModelForm):
    """Form for composing and replying to messages."""
    recipient = forms.ModelChoiceField(
        queryset=User.objects.none(),
        empty_label="Select recipient",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    subject = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Subject',
        }),
    )
    body = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-textarea',
            'placeholder': 'Write your message...',
            'rows': 6,
        }),
    )

    class Meta:
        model = Message
        fields = ['recipient', 'subject', 'body']

    def __init__(self, *args, **kwargs):
        self.sender = kwargs.pop('sender', None)
        super().__init__(*args, **kwargs)
        # Exclude current user from recipient choices
        if self.sender:
            self.fields['recipient'].queryset = User.objects.exclude(pk=self.sender.pk).order_by('name', 'email')

    def clean_recipient(self):
        recipient = self.cleaned_data.get('recipient')
        if not recipient:
            raise forms.ValidationError("Please select a recipient.")
        if recipient == self.sender:
            raise forms.ValidationError("You cannot send a message to yourself.")
        return recipient
