from django.contrib import admin
from django.urls import path
from voters.views import (
    VotersView,
    GetVoterView,
    CandidatesView,
    CastVoteView,
    CandidateVotesView,
    ResultsView,
    WinnerView,
    VoteTimelineView,
    WeightedVoteView,
    VoteRangeView,
    EncryptedBallotView,     # Q16
    HomomorphicTallyView,    # Q17
    DifferentialPrivacyView, # Q18
    RankedChoiceBallotView,  # Q19
    RiskLimitingAuditView,   # Q20
)

urlpatterns = [

    # Voter APIs
    path('api/voters', VotersView.as_view()),                   # GET all (223), POST create (218/409/422)
    path('api/voters/<int:voter_id>', GetVoterView.as_view()),  # GET one (222/417), PUT (224/422), DELETE (225/417)

    # Candidate APIs
    path('api/candidates', CandidatesView.as_view()),           # POST register (226), GET list (227), GET filtered (230)
    path('api/candidates/<int:candidate_id>/votes', CandidateVotesView.as_view()),  # GET vote count (229)

    # Voting APIs
    path('api/votes', CastVoteView.as_view()),                  # POST vote (228/409/422)
    path('api/votes/weighted', WeightedVoteView.as_view()),     # POST weighted vote (234)
    path('api/votes/timeline', VoteTimelineView.as_view()),     # GET vote timeline (233)
    path('api/votes/range', VoteRangeView.as_view()),           # GET votes in range (235)

    # Results APIs
    path('api/results', ResultsView.as_view()),                 # GET leaderboard (231)
    path('api/results/winner', WinnerView.as_view()),           # GET winner(s) (232)

    # Advanced Ballot / Audit APIs
    path('api/ballots/encrypted', EncryptedBallotView.as_view()),      # POST encrypted ballot (236/425)
    path('api/results/homomorphic', HomomorphicTallyView.as_view()),   # POST tally (237)
    path('api/analytics/dp', DifferentialPrivacyView.as_view()),       # POST DP query (238)
    path('api/ballots/ranked', RankedChoiceBallotView.as_view()),      # POST ranked ballot (239)
    path('api/audits/plan', RiskLimitingAuditView.as_view()),          # POST audit plan (240)
]
