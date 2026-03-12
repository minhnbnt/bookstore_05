from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import Manager, ManagerSession
from .serializers import ManagerSerializer, ManagerCreateSerializer, ManagerLoginSerializer


class ManagerListCreate(APIView):
    """GET: list managers. POST: create manager."""

    def get(self, request):
        managers = Manager.objects.all().order_by('-created_at')
        serializer = ManagerSerializer(managers, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = ManagerCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        manager = serializer.save()
        return Response(ManagerSerializer(manager).data, status=status.HTTP_201_CREATED)


class ManagerDetail(APIView):
    """GET/PUT/DELETE a specific manager."""

    def _get_manager(self, pk):
        try:
            return Manager.objects.get(pk=pk)
        except Manager.DoesNotExist:
            return None

    def get(self, request, pk):
        manager = self._get_manager(pk)
        if not manager:
            return Response({"error": "Manager not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(ManagerSerializer(manager).data)

    def put(self, request, pk):
        manager = self._get_manager(pk)
        if not manager:
            return Response({"error": "Manager not found"}, status=status.HTTP_404_NOT_FOUND)

        manager.name = request.data.get("name", manager.name)
        manager.email = request.data.get("email", manager.email)
        if "password" in request.data:
            manager.set_password(request.data["password"])
        if "is_superadmin" in request.data:
            manager.is_superadmin = bool(request.data["is_superadmin"])
        manager.save()
        return Response(ManagerSerializer(manager).data)

    def delete(self, request, pk):
        manager = self._get_manager(pk)
        if not manager:
            return Response({"error": "Manager not found"}, status=status.HTTP_404_NOT_FOUND)
        manager.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ManagerLogin(APIView):
    """POST: login with email + password, return token."""

    def post(self, request):
        serializer = ManagerLoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']

        try:
            manager = Manager.objects.get(email=email)
        except Manager.DoesNotExist:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        if not manager.check_password(password):
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        session = ManagerSession.create_for_manager(manager)
        return Response({
            "manager": ManagerSerializer(manager).data,
            "token": session.token,
            "expires_at": session.expires_at.isoformat(),
        })


class ManagerLogout(APIView):
    """POST: invalidate token. Header: X-Manager-Token"""

    def post(self, request):
        token = request.headers.get("X-Manager-Token", "")
        if not token:
            return Response({"error": "Token required"}, status=status.HTTP_400_BAD_REQUEST)
        deleted, _ = ManagerSession.objects.filter(token=token).delete()
        if deleted:
            return Response({"message": "Logged out"})
        return Response({"error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)


class ManagerVerify(APIView):
    """GET: verify token validity. Header: X-Manager-Token"""

    def get(self, request):
        token = request.headers.get("X-Manager-Token", "")
        if not token:
            return Response({"valid": False, "error": "Token required"}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            session = ManagerSession.objects.select_related('manager').get(token=token)
        except ManagerSession.DoesNotExist:
            return Response({"valid": False, "error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)

        if session.is_expired:
            session.delete()
            return Response({"valid": False, "error": "Token expired"}, status=status.HTTP_401_UNAUTHORIZED)

        manager = session.manager
        return Response({
            "valid": True,
            "manager_id": manager.id,
            "name": manager.name,
            "email": manager.email,
            "is_superadmin": manager.is_superadmin,
        })