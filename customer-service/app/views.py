import hashlib

from django.contrib.auth.hashers import check_password, make_password
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

import requests

from .models import Customer
from .serializers import CustomerSerializer

CART_SERVICE_URL = "http://cart-service:8000"


class CustomerListCreate(APIView):
    def get(self, request):
        customers = Customer.objects.all()
        serializer = CustomerSerializer(customers, many=True)
        return Response(serializer.data)

    def post(self, request):
        data = request.data.copy()
        password = data.get("password", "")
        if not password:
            return Response({"error": "Password is required"}, status=status.HTTP_400_BAD_REQUEST)

        data["password_hash"] = make_password(password)

        serializer = CustomerSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        customer = serializer.save()

        requests.post(
            f"{CART_SERVICE_URL}/carts/",
            json={"customer_id": customer.id},
        )

        return Response(
            {"id": customer.id, "name": customer.name, "email": customer.email},
            status=status.HTTP_201_CREATED,
        )


class CustomerLogin(APIView):
    def post(self, request):
        email = request.data.get("email", "").strip().lower()
        password = request.data.get("password", "")

        if not email or not password:
            return Response(
                {"error": "Email và mật khẩu không được để trống"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            customer = Customer.objects.get(email__iexact=email)
        except Customer.DoesNotExist:
            return Response(
                {"error": "Email hoặc mật khẩu không đúng"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not check_password(password, customer.password_hash):
            return Response(
                {"error": "Email hoặc mật khẩu không đúng"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {"id": customer.id, "name": customer.name, "email": customer.email},
            status=status.HTTP_200_OK,
        )