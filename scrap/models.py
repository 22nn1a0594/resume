from django.db import models

class Resume(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    ats_score = models.FloatField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        return self.name 