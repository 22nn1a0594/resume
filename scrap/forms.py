
# scrap/forms.py

from django import forms

class ResumeJobForm(forms.Form):
    resume = forms.FileField(label='Upload Resume')
    position = forms.CharField(label='Enter Job Role', max_length=100)

class UploadZipForm(forms.Form):
    zip_file = forms.FileField(label='Upload ZIP of Resumes')
    job_description = forms.CharField(
        label='Paste Job Description',
        widget=forms.Textarea(attrs={'rows': 6, 'placeholder': 'Paste the job description here...'}),
        required=True
        )