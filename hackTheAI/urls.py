from django.contrib import admin
from django.urls import path
from voters.views import VotersView, GetVoterView

urlpatterns = [
    path('admin/', admin.site.urls),

    # Voter APIs
    path('api/voters', VotersView.as_view()),                  # GET all voters, POST create voter
    path('api/voters/<int:voter_id>', GetVoterView.as_view()), # GET single voter by id
]
