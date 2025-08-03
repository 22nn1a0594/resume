
from django.urls import path
from .views import resume_job_match_view, login_page, home_page, register_page
from . import views 
urlpatterns = [
    path('',views.first_page, name="first"),
    path('login/', login_page, name="login"),
    path('hrlogin/',views.hrlogin_page, name="hrlogin"),
    path('home/', home_page, name="home"),
    path('register/', register_page, name='register'),
    path('hr/', views.upload_zip, name='upload_resumes'),
    path('match-results/', resume_job_match_view, name='resume_job_match'),
]



