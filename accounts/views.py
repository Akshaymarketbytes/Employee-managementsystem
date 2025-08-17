from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView as SimpleJWTTokenRefreshView
from django.contrib.auth import get_user_model
from .models import Employee, DynamicField
from .serializers import (
    UserSerializer, EmployeeCreateSerializer, EmployeeSerializer,
    ChangePasswordSerializer, ProfileSerializer, CustomTokenObtainPairSerializer,
    DynamicFieldSerializer
)
import logging
import traceback

logger = logging.getLogger(__name__)

User = get_user_model()

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response({"message": "User registered successfully", "user_id": user.id}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class TokenRefreshView(SimpleJWTTokenRefreshView):
    pass

class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "Password changed successfully"}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = ProfileSerializer(request.user)
        return Response(serializer.data)

    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return EmployeeCreateSerializer
        return EmployeeSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            # Serialize the created employee with EmployeeSerializer to ensure consistency
            employee_serializer = EmployeeSerializer(serializer.instance)
            return Response(employee_serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except Exception as e:
            logger.error(f"Error in EmployeeViewSet.create: {str(e)}\n{traceback.format_exc()}")
            # If the employee was created but an error occurred during serialization, try to return it
            if hasattr(serializer, 'instance') and serializer.instance:
                employee_serializer = EmployeeSerializer(serializer.instance)
                return Response(
                    {"message": "Employee created successfully", "data": employee_serializer.data},
                    status=status.HTTP_201_CREATED
                )
            return Response(
                {"error": "Failed to create employee due to an internal error."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class DynamicFieldViewSet(viewsets.ModelViewSet):
    queryset = DynamicField.objects.all()
    serializer_class = DynamicFieldSerializer
    permission_classes = [IsAuthenticated]