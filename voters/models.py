from django.db import models

# Create your models here.

class Voter(models.Model):
    voter_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    age = models.PositiveIntegerField()
    has_voted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} - {self.voter_id}"
