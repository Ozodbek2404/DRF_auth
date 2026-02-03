from django.contrib.auth.password_validation import validate_password
from django.db.models import CharField, Q
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from .models import *
from shared.utility import *
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate


# auth_validate --> phone_number or email
# create --> send_mail or send_phone
# validate_email_phone_number --> email or phone_number


class SignUpSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(read_only=True)
    auth_type = serializers.CharField(read_only=True, required=False)
    auth_status = serializers.CharField(read_only=True, required=False)

    def __init__(self, *args, **kwargs):
        super(SignUpSerializer, self).__init__(*args, **kwargs)
        self.fields['email_phone_number'] = serializers.CharField(required=False)

    class Meta:
        model = User
        fields = [
            'id',
            'auth_type',
            'auth_status'
        ]

    def create(self, validated_data):
        user = super(SignUpSerializer, self).create(validated_data)
        if user.auth_type == VIA_EMAIL:
            code = user.generate_code(VIA_EMAIL)
            print(code)
            # send_mail(user.email,code)
        elif user.auth_type == VIA_PHONE:
            code = user.generate_code(VIA_PHONE)
            print(code)
            # send_phone_number(user.phone_number,code)
        user.save()
        return user

    def validate(self, data):
        super(SignUpSerializer, self).validate(data)
        data = self.auth_validate(data)
        return data

    @staticmethod
    def auth_validate(data):
        user_input = str(data.get('email_phone_number'))
        user_input_type = email_or_phone_number(user_input)
        if user_input_type == 'email':
            data = {
                'email': user_input,
                'auth_type': VIA_EMAIL
            }
        elif user_input_type == 'phone':
            data = {
                'phone_number': user_input,
                'auth_type': VIA_PHONE
            }
        else:
            data = {
                'success': False,
                'message': 'Telefon raqam yoki email kiriting'
            }
            raise ValidationError(data)

        return data

    def validate_email_phone_number(self, value):
        value = value.lower()
        if value and User.objects.filter(email=value).exists():
            raise ValidationError("Bu email mavjud")
        elif value and User.objects.filter(phone_number=value).exists():
            raise ValidationError("Bu telefon raqam mavjud")
        return value

    def to_representation(self, instance):
        data = super(SignUpSerializer, self).to_representation(instance)
        data.update(instance.token())
        return data


class UserChangeInfoSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False)
    last_name = serializers.CharField(required=False)
    username = serializers.CharField(required=False)
    password = serializers.CharField(required=False)
    confirm_password = serializers.CharField(required=False)

    def validate(self, data):
        password = data.get('password', None)
        confirm_password = data.get('confirm_password', None)
        if password and confirm_password and password != confirm_password:
            data = {
                'success': False,
                'message': 'Parollar mos emas'
            }
            raise ValidationError(data)

        if password:
            validate_password(password)
            validate_password(confirm_password)

        return data

    def validate_username(self, username):
        user = User.objects.filter(username=username).exists()
        if user:
            data = {
                'success': False,
                'message': 'Bu username mavjud'
            }
            raise ValidationError(data)
        if username.isdigit() or len(username) < 2:
            data = {
                'success': False,
                'message': 'Username talabga mos kelmaydi'
            }
            raise ValidationError(data)
        return username

    def update(self, instance, validated_data):
        instance.username = validated_data.get('username')
        instance.last_name = validated_data.get('last_name', instance.last_name)
        instance.first_name = validated_data.get('first_name', instance.first_name)
        instance.password = validated_data.get('password', instance.password)
        if validated_data.get('password'):
            instance.set_password(validated_data.get('password'))
        if instance.auth_status == CODE_VERIFIED:
            instance.auth_status = DONE
        instance.save()
        return instance


class UserPhotoSerializer(serializers.Serializer):
    photo = serializers.ImageField()

    def validate_photo(self, photo):
        if not photo.name.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
            raise ValidationError(
                "Faqat jpg, jpeg, png yoki webp formatdagi rasmlar ruxsat etiladi"
            )

        max_size = 2 * 1024 * 1024  # 2 MB
        if photo.size > max_size:
            raise ValidationError(
                "Rasm hajmi 2 MB dan oshmasligi kerak"
            )

        return photo

    def update(self, instance, validated_data):
        photo = validated_data.get('photo')
        if photo and instance.auth_status in [DONE, PHOTO_DONE]:
            instance.photo = photo
            instance.auth_status = PHOTO_DONE
        instance.save()
        return instance


class LoginSerializer(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super(LoginSerializer, self).__init__(*args, **kwargs)
        self.fields['userinput'] = serializers.CharField(required=False)
        self.fields['username'] = serializers.CharField(required=False, read_only=True)

        def auth_validate(self, data):
            userinput = str(data.get('userinput'))
            password = data.get('password')
            user_input_type = user_check_type(userinput)
            if user_input_type == 'username':
                username = userinput
            elif user_input_type == 'phone':
                user = self.get_user(userinput)
                username = user.username
            elif user_input_type == 'email':
                user = User.objects.get(email__iexact=userinput)
                username = user.username

            else:
                data = {
                    'success': False,
                    'message': 'Telefon raqam yoki email yoki username kiriting'
                }
                raise ValidationError(data)

            authenticate_kwargs = {
                self.username_field: username,
                'password': password
            }

            user = User.objects.filter(username=username).first()
            if user.exists() and user.auth_status in [NEW, CODE_VERIFIED]:
                data = {
                    'success': False,
                    'message': 'Siz toliq royhatdan otmagansiz'
                }
                raise ValidationError(data)

            user = authenticate(**authenticate_kwargs)
            self.user = user
            return user

    @staticmethod
    def get_user(userinput):
        user = User.objects.filter(Q(phone_number=userinput) | Q(email=userinput)).first()
        if not user.exists():
            data = {
                'success': False,
                'message': 'Bu email yoki telefon raqam mavjud emas'
            }
            raise ValidationError(data)
        return user

    def update(self, instance, validated_data):
        data = super(LoginSerializer, self).update(instance, validated_data)
        data = self.user.token()
        data['auth_status'] = self.user.auth_status

        return data
