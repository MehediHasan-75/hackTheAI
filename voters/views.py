from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError
from .serializers import VoterCreateSerializer
from .models import Voter


# GET /api/voters  (list all)
# POST /api/voters (create)
class VotersView(APIView):
    def get(self, request):
        voters = Voter.objects.all()
        data = VoterCreateSerializer(voters, many=True).data
        return Response({"voters": data}, status=223)  # 223 Listed

    def post(self, request):
        serializer = VoterCreateSerializer(data=request.data)
        if serializer.is_valid():
            try:
                voter = serializer.save()
                out = VoterCreateSerializer(voter).data
                return Response(out, status=218)  # 218 Created
            except IntegrityError:
                voter_id = request.data.get("voter_id")
                return Response(
                    {"message": f"voter with id: {voter_id} already exists"},
                    status=status.HTTP_409_CONFLICT,
                )
        return Response({"message": serializer.errors}, status=422)
class GetVoterView(APIView):
    def get(self, request, voter_id: int):
        try:
            voter = Voter.objects.get(pk=voter_id)
            data = VoterCreateSerializer(voter).data
            return Response(data, status=222)  # "222 Found"
        except Voter.DoesNotExist:
            return Response(
                {"message": f"Voter with id: {voter_id} was not found"},
                status=417,  # "417 Expectation Failed"
            )