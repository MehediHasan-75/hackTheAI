from django.contrib import admin
from django.urls import path
from voters.views import (
    VotersView,
    GetVoterView,
    CandidatesView,
    CastVoteView,
    CandidateVotesView,
)

urlpatterns = [
    path('admin/', admin.site.urls),

    # Voter APIs
    path('api/voters', VotersView.as_view()),                   # GET all (223), POST create (218/409/422)
    path('api/voters/<int:voter_id>', GetVoterView.as_view()),  # GET one (222/417), PUT (224/422), DELETE (225/417)

    # Candidate APIs
    path('api/candidates', CandidatesView.as_view()),           # POST register (226), GET list (227), GET filtered (230)
    path('api/candidates/<int:candidate_id>/votes', CandidateVotesView.as_view()),  # GET vote count (229)

    # Voting API
    path('api/votes', CastVoteView.as_view()),                  # POST vote (228/409/422)
]
