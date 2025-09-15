from django.db import models

# Create your models here.

class Voter(models.Model):
    voter_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    age = models.PositiveIntegerField()
    has_voted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.name} - {self.voter_id}"
class Candidate(models.Model):
    candidate_id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=255)
    party = models.CharField(max_length=255)

class Vote(models.Model):
    voter = models.OneToOneField('Voter', on_delete=models.CASCADE)  # prevent duplicate voting
    candidate = models.ForeignKey('Candidate', on_delete=models.CASCADE)
    weight = models.PositiveIntegerField(default=1)                    # NEW: for weighted votes (Q14)
    timestamp = models.DateTimeField(auto_now_add=True)
