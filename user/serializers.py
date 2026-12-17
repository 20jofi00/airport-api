from django.contrib.auth import get_user_model
from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = get_user_model()
        fields = ("id", "email", "password", "is_staff")
        read_only_fields = ("is_staff",)
        extra_kwargs = {
            "password": {
                "write_only": True,
                "trim_whitespace": False,
            }
        }

    def create(self, validated_data):
        return get_user_model().objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save()

        return user

    def validate(self, attrs):
        user = get_user_model()(
            email=attrs.get("email", getattr(self.instance, "email", "")),
        )

        password = attrs.get("password")
        if password is not None:
            try:
                validate_password(password, user=user)
            except ValidationError as error:
                raise serializers.ValidationError(
                    {"password": error.messages}
                ) from error

        return attrs

    def validate_email(self, value):
        email = get_user_model().objects.normalize_email(value)
        users = get_user_model().objects.filter(email__iexact=email)

        if self.instance is not None:
            users = users.exclude(pk=self.instance.pk)

        if users.exists():
            raise serializers.ValidationError(
                "User with this email already exists."
            )

        return email
