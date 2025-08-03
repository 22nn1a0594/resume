from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.mail import send_mail
from django.conf import settings

import os, zipfile, tempfile
import requests

from .forms import ResumeJobForm, UploadZipForm
from .models import Resume
from .utils import (
    read_resume_file,
    process_resume_against_job,
    extract_text_and_email,
    calculate_ats_score,
    extract_apply_link,
    extract_keywords_from_jd,
)


def home_page(request):
    return render(request, 'home.html')


def first_page(request):
    return render(request, 'first.html')


def register_page(request):
    if request.method == "POST":
        username = request.POST.get('un')
        password = request.POST.get('ps')
        conpass = request.POST.get('ps1')

        if password != conpass:
            return render(request, 'register.html', {'error': "Passwords do not match"})
        if User.objects.filter(username=username).exists():
            return render(request, 'register.html', {'error': "Username already exists"})
        User.objects.create_user(username=username, password=password)
        return redirect('login')
    return render(request, 'register.html')


def login_page(request):
    if request.method == "POST":
        username = request.POST.get('un')
        password = request.POST.get('ps')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('resume_job_match')
        else:
            return render(request, 'login.html', {'error': "Invalid username or password"})
    return render(request, 'login.html')


def hrlogin_page(request):
    if request.method == "POST":
        username = request.POST.get('un')
        password = request.POST.get('ps')
        d = {'Paladugu': 'Shaik@2026', 'Karima': 'Guntur12'}
        if username in d:
            user = authenticate(request, username=username, password=password)
            login(request, user)
            return redirect('upload_resumes')
        else:
            return render(request, 'hrlogin.html', {'error': "Invalid username or password"})
    return render(request, 'hrlogin.html')


def resume_job_match_view(request):
    results = []

    if request.method == 'POST':
        form = ResumeJobForm(request.POST, request.FILES)

        if form.is_valid():
            resume_file = request.FILES['resume']
            keyword = form.cleaned_data['position']

            # Read the uploaded resume
            resume_text = read_resume_file(resume_file)

            # Fetch job listings from your deployed site
            api_url = f'https://career-site-42kf.onrender.com/api/search?q={keyword}'
            response = requests.get(api_url)

            if response.status_code == 200:
                jobs = response.json()
                for job in jobs:
                    ats_score, suggestions = process_resume_against_job(resume_text, job)
                    job['ats_score'] = ats_score
                    job['suggestions'] = suggestions
                    job['apply_link'] = extract_apply_link(job.get('description', ''))
                    results.append(job)
            else:
                print("❌ Failed to fetch jobs from API")
    else:
        form = ResumeJobForm()

    return render(request, 'match_results.html', {'form': form, 'results': results})


def upload_zip(request):
    resumes = []  # Store current uploaded resumes only

    if request.method == 'POST':
        form = UploadZipForm(request.POST, request.FILES)

        # ✅ Clear old resume entries before new upload
        Resume.objects.all().delete()

        if 'upload' in request.POST and form.is_valid():
            zip_file = request.FILES['zip_file']
            job_description = form.cleaned_data['job_description']

            # ✅ Extract keywords from job description
            keywords = extract_keywords_from_jd(job_description)

            with tempfile.TemporaryDirectory() as tmpdirname:
                with zipfile.ZipFile(zip_file) as zf:
                    zf.extractall(tmpdirname)

                    existing_names = set()  # ✅ Prevent duplicate names in a single upload

                    for filename in os.listdir(tmpdirname):
                        if filename.endswith('.pdf') or filename.endswith('.docx'):
                            name = filename.replace('.pdf', '').replace('.docx', '')

                            if name in existing_names:
                                continue  # Skip duplicates
                            existing_names.add(name)

                            filepath = os.path.join(tmpdirname, filename)
                            text, email = extract_text_and_email(filepath)
                            score = calculate_ats_score(text, keywords)

                            resume = Resume.objects.create(
                                name=name,
                                email=email,
                                ats_score=score
                            )
                            resumes.append(resume)

            messages.success(request, f"{len(resumes)} resumes uploaded and scored successfully.")

        # ✅ Handle email sending to only current uploaded resumes (score ≥ 70)
        elif 'send_email' in request.POST:
            shortlisted = Resume.objects.filter(ats_score__gte=70)
            count = 0

            for r in shortlisted:
                print(f"✅ Sending to: {r.name} - Score: {r.ats_score}")
                if r.email and r.ats_score >= 70:  # Safety check
                    send_mail(
                        subject='Your Resume has been Shortlisted!',
                        message=(
                            f"Hi {r.name},\n\n"
                            f"Congratulations! Your resume has been shortlisted "
                            f"with an ATS score of {r.ats_score:.2f}%. We will get back to you soon."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[r.email],
                        fail_silently=True,
                    )
                    count += 1

            messages.success(request, f"Emails sent to {count} shortlisted candidates!")

    else:
        form = UploadZipForm()

    return render(request, 'hr.html', {'form': form, 'resumes': resumes})