from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Staff, StaffSession
from .serializers import (
    StaffSerializer, StaffCreateSerializer,
    StaffLoginSerializer, StaffSessionSerializer,
)


class StaffListCreate(APIView):
    """GET: list all staff. POST: create a new staff member."""

    def get(self, request):
        staff_list = Staff.objects.all().order_by('-created_at')
        serializer = StaffSerializer(staff_list, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = StaffCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        staff = serializer.save()
        return Response(StaffSerializer(staff).data, status=status.HTTP_201_CREATED)


class StaffDetail(APIView):
    """GET/PUT/PATCH/DELETE a specific staff member."""

    def _get_staff(self, pk):
        try:
            return Staff.objects.get(pk=pk)
        except Staff.DoesNotExist:
            return None

    def get(self, request, pk):
        staff = self._get_staff(pk)
        if not staff:
            return Response({"error": "Staff not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(StaffSerializer(staff).data)

    def put(self, request, pk):
        staff = self._get_staff(pk)
        if not staff:
            return Response({"error": "Staff not found"}, status=status.HTTP_404_NOT_FOUND)

        staff.name = request.data.get("name", staff.name)
        staff.email = request.data.get("email", staff.email)
        staff.role = request.data.get("role", staff.role)
        if "password" in request.data:
            staff.set_password(request.data["password"])
        staff.save()
        return Response(StaffSerializer(staff).data)

    def patch(self, request, pk):
        staff = self._get_staff(pk)
        if not staff:
            return Response({"error": "Staff not found"}, status=status.HTTP_404_NOT_FOUND)

        if "is_active" in request.data:
            staff.is_active = bool(request.data["is_active"])
        if "name" in request.data:
            staff.name = request.data["name"]
        if "role" in request.data:
            staff.role = request.data["role"]
        staff.save()
        return Response(StaffSerializer(staff).data)

    def delete(self, request, pk):
        staff = self._get_staff(pk)
        if not staff:
            return Response({"error": "Staff not found"}, status=status.HTTP_404_NOT_FOUND)
        staff.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class StaffLogin(APIView):
    """POST: login with email + password, return token."""

    def post(self, request):
        serializer = StaffLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        try:
            staff = Staff.objects.get(email=email)
        except Staff.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not staff.check_password(password):
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not staff.is_active:
            return Response({"error": "Account is deactivated"}, status=status.HTTP_403_FORBIDDEN)

        session = StaffSession.create_for_staff(staff)
        return Response({
            "staff": StaffSerializer(staff).data,
            "token": session.token,
            "expires_at": session.expires_at.isoformat(),
        })


class StaffLogout(APIView):
    """POST: invalidate token. Header: X-Staff-Token"""

    def post(self, request):
        token = request.headers.get("X-Staff-Token", "")
        if not token:
            return Response({"error": "Token required"}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = StaffSession.objects.filter(token=token).delete()
        if deleted:
            return Response({"message": "Logged out"})
        return Response({"error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)


class StaffVerify(APIView):
    """GET: verify token validity. Header: X-Staff-Token"""

    def get(self, request):
        token = request.headers.get("X-Staff-Token", "")
        if not token:
            return Response({"valid": False, "error": "Token required"}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            session = StaffSession.objects.select_related('staff').get(token=token)
        except StaffSession.DoesNotExist:
            return Response({"valid": False, "error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)

        if session.is_expired:
            session.delete()
            return Response({"valid": False, "error": "Token expired"}, status=status.HTTP_401_UNAUTHORIZED)

        staff = session.staff
        return Response({
            "valid": True,
            "staff_id": staff.id,
            "name": staff.name,
            "email": staff.email,
            "role": staff.role,
        })