from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Employee, CustomUser, DynamicField
from django.utils.timezone import now
from django.db import IntegrityError
import logging

logger = logging.getLogger(__name__)

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'email', 'password', 'phone_number', 'department', 'job_title', 'date_of_joining']
        extra_kwargs = {
            'password': {'write_only': True},
            'username': {'required': True},
            'email': {'required': True}
        }

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This username is already in use.")
        return value

    def create(self, validated_data):
        try:
            user = User.objects.create_user(
                username=validated_data['username'],
                email=validated_data['email'],
                password=validated_data.get('password', 'Default@12345'),
                full_name=validated_data.get('full_name', ''),
                phone_number=validated_data.get('phone_number', ''),
                department=validated_data.get('department', ''),
                job_title=validated_data.get('job_title', ''),
                date_of_joining=validated_data.get('date_of_joining', None)
            )
            return user
        except IntegrityError as e:
            logger.error(f"IntegrityError in UserSerializer.create: {str(e)}")
            raise serializers.ValidationError({'error': 'Username or email already exists.'})
        except Exception as e:
            logger.error(f"Unexpected error in UserSerializer.create: {str(e)}")
            raise serializers.ValidationError({'error': 'Failed to create user.'})

    def update(self, instance, validated_data):
        instance.full_name = validated_data.get('full_name', instance.full_name)
        instance.email = validated_data.get('email', instance.email)
        instance.phone_number = validated_data.get('phone_number', instance.phone_number)
        instance.department = validated_data.get('department', instance.department)
        instance.job_title = validated_data.get('job_title', instance.job_title)
        instance.date_of_joining = validated_data.get('date_of_joining', instance.date_of_joining)
        if 'password' in validated_data:
            instance.set_password(validated_data['password'])
        instance.save()
        return instance

class DynamicFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = DynamicField
        fields = ['id', 'label', 'field_type', 'order']

class EmployeeCreateSerializer(serializers.Serializer):
    name = serializers.CharField()
    email = serializers.EmailField()
    phone_number = serializers.CharField(required=False, allow_blank=True)
    department = serializers.CharField(required=False, allow_blank=True)
    job_title = serializers.CharField(required=False, allow_blank=True)
    date_of_joining = serializers.DateField(required=False, allow_null=True)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("This email is already used as a username.")
        return value

    def create(self, validated_data):
        try:
            user_data = {
                'username': validated_data['email'],
                'email': validated_data['email'],
                'full_name': validated_data['name'],
                'phone_number': validated_data.get('phone_number', ''),
                'department': validated_data.get('department', ''),
                'job_title': validated_data.get('job_title', ''),
                'date_of_joining': validated_data.get('date_of_joining', None),
                'password': 'Default@12345'
            }
            user_serializer = UserSerializer(data=user_data)
            user_serializer.is_valid(raise_exception=True)
            user = user_serializer.save()
            employee = Employee.objects.create(user=user)
            return employee
        except IntegrityError as e:
            logger.error(f"IntegrityError in EmployeeCreateSerializer.create: {str(e)}")
            raise serializers.ValidationError({'error': 'Username or email already exists.'})
        except Exception as e:
            logger.error(f"Unexpected error in EmployeeCreateSerializer.create: {str(e)}")
            raise serializers.ValidationError({'error': 'Failed to create employee.'})

class EmployeeSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source='user.full_name')
    email = serializers.CharField(source='user.email')
    phone_number = serializers.CharField(source='user.phone_number')
    department = serializers.CharField(source='user.department')
    job_title = serializers.CharField(source='user.job_title')
    date_of_joining = serializers.DateField(source='user.date_of_joining')

    class Meta:
        model = Employee
        fields = ['id', 'name', 'email', 'phone_number', 'department', 'job_title', 'date_of_joining', 'created_at']
        read_only_fields = ['id', 'created_at']

    def update(self, instance, validated_data):
        user = instance.user
        user.full_name = validated_data.get('name', user.full_name)
        user.email = validated_data.get('email', user.email)
        user.phone_number = validated_data.get('phone_number', user.phone_number)
        user.department = validated_data.get('department', user.department)
        user.job_title = validated_data.get('job_title', user.job_title)
        user.date_of_joining = validated_data.get('date_of_joining', user.date_of_joining)
        user.save()
        return instance

class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, min_length=6)

    def validate(self, data):
        user = self.context['request'].user
        if not user.check_password(data.get('old_password')):
            raise serializers.ValidationError({'old_password': 'Old password is incorrect.'})
        if data.get('old_password') == data.get('new_password'):
            raise serializers.ValidationError({'new_password': 'New password must be different from the old password.'})
        return data

    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'full_name', 'email', 'phone_number', 'department', 'job_title', 'date_of_joining']
        extra_kwargs = {
            'username': {'read_only': True},
            'email': {'read_only': True},
        }

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        refresh = self.get_token(self.user)
        data['refresh'] = str(refresh)
        data['access'] = str(refresh.access_token)
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'email': self.user.email,
            'full_name': self.user.full_name,
            'phone_number': self.user.phone_number,
            'department': self.user.department,
            'job_title': self.user.job_title,
            'date_of_joining': self.user.date_of_joining
        }
        return data