import hashlib

from django.contrib.auth.hashers import check_password, make_password
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

import requests

from .models import Customer, CustomerAddress, CustomerToken
from .serializers import CustomerSerializer, CustomerAddressSerializer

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


class CustomerDetail(APIView):
    """GET/PUT a specific customer."""

    def get(self, request, pk):
        try:
            customer = Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)
        return Response(CustomerSerializer(customer).data)

    def put(self, request, pk):
        try:
            customer = Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

        customer.name = request.data.get("name", customer.name)
        if "email" in request.data:
            customer.email = request.data["email"]
        customer.save()
        return Response(CustomerSerializer(customer).data)


class CustomerPasswordChange(APIView):
    """PATCH to change password."""

    def patch(self, request, pk):
        try:
            customer = Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

        old_password = request.data.get("old_password", "")
        new_password = request.data.get("new_password", "")

        if not customer.check_password(old_password):
            return Response({"error": "Old password is incorrect"}, status=status.HTTP_400_BAD_REQUEST)
        if not new_password:
            return Response({"error": "New password is required"}, status=status.HTTP_400_BAD_REQUEST)

        customer.set_password(new_password)
        customer.save()
        return Response({"message": "Password changed successfully"})


class CustomerVerify(APIView):
    """POST: verify customer token."""

    def post(self, request):
        token = request.data.get("token", "") or request.headers.get("X-Customer-Token", "")
        if not token:
            return Response({"valid": False, "error": "Token required"}, status=status.HTTP_401_UNAUTHORIZED)

        try:
            session = CustomerToken.objects.select_related('customer').get(token=token)
        except CustomerToken.DoesNotExist:
            return Response({"valid": False, "error": "Invalid token"}, status=status.HTTP_401_UNAUTHORIZED)

        if session.is_expired:
            session.delete()
            return Response({"valid": False, "error": "Token expired"}, status=status.HTTP_401_UNAUTHORIZED)

        customer = session.customer
        return Response({
            "valid": True,
            "customer_id": customer.id,
            "name": customer.name,
            "email": customer.email,
        })


class CustomerAddressListCreate(APIView):
    """GET/POST addresses for a customer."""

    def get(self, request, pk):
        addresses = CustomerAddress.objects.filter(customer_id=pk)
        return Response(CustomerAddressSerializer(addresses, many=True).data)

    def post(self, request, pk):
        try:
            Customer.objects.get(pk=pk)
        except Customer.DoesNotExist:
            return Response({"error": "Customer not found"}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['customer'] = pk
        serializer = CustomerAddressSerializer(data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class CustomerAddressDetail(APIView):
    """PUT/DELETE a specific address."""

    def put(self, request, pk, addr_id):
        try:
            address = CustomerAddress.objects.get(pk=addr_id, customer_id=pk)
        except CustomerAddress.DoesNotExist:
            return Response({"error": "Address not found"}, status=status.HTTP_404_NOT_FOUND)

        data = request.data.copy()
        data['customer'] = pk
        serializer = CustomerAddressSerializer(address, data=data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk, addr_id):
        try:
            address = CustomerAddress.objects.get(pk=addr_id, customer_id=pk)
        except CustomerAddress.DoesNotExist:
            return Response({"error": "Address not found"}, status=status.HTTP_404_NOT_FOUND)
        address.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomerAddressSetDefault(APIView):
    """PATCH to set an address as default."""

    def patch(self, request, pk, addr_id):
        try:
            address = CustomerAddress.objects.get(pk=addr_id, customer_id=pk)
        except CustomerAddress.DoesNotExist:
            return Response({"error": "Address not found"}, status=status.HTTP_404_NOT_FOUND)

        # Unset all other defaults
        CustomerAddress.objects.filter(customer_id=pk).update(is_default=False)
        address.is_default = True
        address.save()
        return Response(CustomerAddressSerializer(address).data)