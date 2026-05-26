from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Profile

User = get_user_model()


class UserMeSerializer(serializers.ModelSerializer):
    """Lecture du user pour GET /me (sans mot de passe)."""

    fullName = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    mustChangePassword = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'email', 'fullName', 'role', 'mustChangePassword')
        read_only_fields = ('id', 'email', 'fullName', 'role', 'mustChangePassword')

    def get_fullName(self, obj):
        return obj.first_name or (obj.email.split('@')[0] if obj.email else '')

    def get_role(self, obj):
        try:
            return obj.profile.role
        except Profile.DoesNotExist:
            return 'simple_user'

    def get_mustChangePassword(self, obj):
        try:
            return obj.profile.must_change_password
        except Profile.DoesNotExist:
            return False


class UserMeUpdateSerializer(serializers.Serializer):
    """Mise à jour partielle pour PATCH /me."""

    fullName = serializers.CharField(required=False, max_length=150, allow_blank=True)
    email = serializers.EmailField(required=False)

    def update(self, instance, validated_data):
        user = instance
        if 'fullName' in validated_data:
            user.first_name = validated_data['fullName'].strip()
        if 'email' in validated_data:
            email = validated_data['email'].strip().lower()
            if User.objects.exclude(pk=user.pk).filter(email=email).exists():
                raise serializers.ValidationError({'email': 'Cette adresse e-mail est déjà utilisée.'})
            user.email = email
            user.username = email
        user.save()
        return user


class AdminCreateUserSerializer(serializers.Serializer):
    """Création d'utilisateur par l'admin (sans mot de passe)."""

    email = serializers.EmailField(write_only=True)
    fullName = serializers.CharField(required=False, allow_blank=True, max_length=150)
    role = serializers.ChoiceField(choices=['admin', 'simple_user'], default='simple_user')

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('Un compte existe déjà avec cette adresse e-mail.')
        return value

    def create(self, validated_data):
        email = validated_data['email']
        user = User.objects.create_user(
            username=email,
            email=email,
            password=None,   # mot de passe inutilisable → première connexion via OTP obligatoire
            first_name=validated_data.get('fullName') or email.split('@')[0],
        )
        user.set_unusable_password()
        user.save(update_fields=['password'])
        profile, _ = Profile.objects.get_or_create(user=user)
        profile.role = validated_data.get('role', 'simple_user')
        profile.must_change_password = True
        profile.save()
        return user


class AdminUserListSerializer(serializers.ModelSerializer):
    """Sérialisation d'un utilisateur pour la liste admin."""

    fullName = serializers.SerializerMethodField()
    role = serializers.SerializerMethodField()
    mustChangePassword = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'email', 'fullName', 'role', 'mustChangePassword', 'is_active')

    def get_fullName(self, obj):
        return obj.first_name or (obj.email.split('@')[0] if obj.email else '')

    def get_role(self, obj):
        try:
            return obj.profile.role
        except Profile.DoesNotExist:
            return 'simple_user'

    def get_mustChangePassword(self, obj):
        try:
            return obj.profile.must_change_password
        except Profile.DoesNotExist:
            return False


class RegisterSerializer(serializers.Serializer):
    """Inscription : email, password, fullName."""

    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})
    fullName = serializers.CharField(required=False, allow_blank=True, max_length=150)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('Un compte existe déjà avec cette adresse e-mail.')
        return value

    def create(self, validated_data):
        email = validated_data['email']
        user = User.objects.create_user(
            username=email,
            email=email,
            password=validated_data['password'],
            first_name=validated_data.get('fullName') or email.split('@')[0],
        )
        return user


class ChangePasswordSerializer(serializers.Serializer):
    """Changement de mot de passe (utilisateur connecté) : new_password uniquement."""

    new_password = serializers.CharField(write_only=True, min_length=8, style={'input_type': 'password'})


class CustomTokenObtainSerializer(serializers.Serializer):
    """Obtain JWT with email + password instead of username."""

    email = serializers.EmailField(write_only=True)
    password = serializers.CharField(write_only=True, style={'input_type': 'password'})

    def validate(self, attrs):
        from django.contrib.auth import authenticate

        email = attrs.get('email', '').strip().lower()
        password = attrs.get('password')
        user = User.objects.filter(email=email).first()
        if user and user.check_password(password):
            if not user.is_active:
                raise serializers.ValidationError('Ce compte est désactivé.')
            return {'user': user}
        raise serializers.ValidationError('E-mail ou mot de passe incorrect.')
