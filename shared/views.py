from django.shortcuts import render
from rest_framework.generics import CreateAPIView, UpdateAPIView
from rest_framework.status import HTTP_200_OK
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from users.models import *
from users.serializers import *
from rest_framework import permissions, status
from rest_framework_simplejwt.views import TokenObtainPairView


class SignUpView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = SignUpSerializer
    permission_classes = (permissions.AllowAny,)


class VerifyCode(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, *args, **kwargs):
        user = self.request.user
        code = self.request.data.get('code')

        self.check_verify_code(user, code)
        data = {
            'success': True,
            'auth_status': user.auth_status,
            'access_token': user.token()['access'],
            'refresh': user.token()['refresh_token']
        }
        return Response(data)

    @staticmethod
    def check_verify_code(user, code):
        verify = user.verify_codes.filter(code=code, confirmed=False, expiration_time__gte=datetime.now())
        if not verify.exists():
            data = {
                'success': False,
                'message': 'Kod eskirgan yoki xato'
            }
            raise ValidationError(data)
        else:
            user.verify_codes.update(confirmed=True)

        if user.auth_status == NEW:
            user.auth_status = CODE_VERIFIED
            user.save()

        return True


class ResendVerifyCode(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        user = request.user
        self.check_code(user)
        if user.auth_type == VIA_EMAIL:
            code = user.generate_code(VIA_EMAIL)
            print(code)
            # send_mail(user.email,code)
        elif user.auth_type == VIA_PHONE:
            code = user.generate_code(VIA_PHONE)
            print(code)
            # send_phone_number(user.phone_number,code)
        data = {
            'success': True,
            'message': 'Code yuborildi'
        }
        return Response(data)

    @staticmethod
    def check_code(user):
        verify = user.verify_codes.filter(confirmed=False, expiration_time__gte=datetime.now())
        if verify.exists() and user.auth_status == NEW:
            data = {
                'success': False,
                'message': 'Sizda active kod mavjud'
            }
            raise ValidationError(data)

        if verify.exists() and user.auth_status != NEW:
            data = {
                'success': False,
                'message': 'Sizda code tasdiqlangan'
            }
            raise ValidationError(data)
        return True


class UserChangeView(UpdateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = UserChangeInfoSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        data = {
            'success': True,
            'message': 'Malumotlaringiz yangilandi'
        }
        return Response(data)

    def partial_update(self, request, *args, **kwargs):
        super().update(request, *args, **kwargs)
        data = {
            'success': True,
            'message': 'Malumotlaringiz qisman yangilandi'
        }
        return Response(data)


class UserPhotoView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def patch(self, request):
        user = self.request.user
        serializer = UserPhotoSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.update(user, serializer.validated_data)

        data = {
            'status': status.HTTP_200_OK,
            'message': 'Rasm ozgartirildi'
        }
        return Response(data)


class LoginView(TokenObtainPairView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = LoginSerializer

# class UserPhotoView(APIView):
#     permission_classes = (permissions.IsAuthenticated,)
#
#     def patch(self, request):
#         user = request.user
#
#         serializer = UserPhotoSerializer(user, data=request.data, partial=True)  # ✅ instance bor
#         serializer.is_valid(raise_exception=True)
#         serializer.save()  # ✅ endi update ishlaydi
#
#         return Response({
#             'status': status.HTTP_200_OK,
#             'message': "Rasm o'zgartirildi",
#             'data': serializer.data
#         }, status=status.HTTP_200_OK)

# class UserChangeView(UpdateAPIView):
#     permission_classes = (permissions.IsAuthenticated,)
#     serializer_class = UserChangeInfoSerializer
#
#     def get_object(self):
#         # Foydalanuvchi faqat o'zini yangilay oladi
#         return self.request.user
#
#     def update(self, request, *args, **kwargs):
#         # partial=True => faqat kiritilgan fieldlar yangilanadi
#         serializer = self.get_serializer(self.get_object(), data=request.data, partial=True)
#         serializer.is_valid(raise_exception=True)
#         serializer.save()
#
#         return Response({
#             'success': True,
#             'message': 'Malumotlaringiz yangilandi'
#         })

# class ResendVerifyCode(APIView):
#     permission_classes = (permissions.IsAuthenticated,)
#
#     def post(self, request):
#         user = request.user
#
#         # Oxirgi tasdiqlanmagan vaqti tugamagan code bormi?
#         active_code = user.verify_codes.filter(
#             confirmed=False,
#             expiration_time__gte=datetime.now()
#         ).first()
#
#         if active_code:
#             # Hali eskirmagan code bor
#             raise ValidationError({
#                 "success": False,
#                 "message": "Code hali eskirmagan. Iltimos biroz kuting."
#             })
#
#         # Agar shu yerga kelsa, demak eski code eskirgan yoki yo‘q
#         # Eski kodlarni confirmed qilib qo‘yamiz (ixtiyoriy, tartib uchun)
#         user.verify_codes.filter(confirmed=False).update(confirmed=True)
#
#         # Yangi code yaratamiz
#         new_code = str(random.randint(100000, 999999))
#         expiration_time = datetime.now() + timedelta(minutes=2)  # 2 daqiqa amal qiladi
#
#         user.verify_codes.create(
#             code=new_code,
#             expiration_time=expiration_time,
#             confirmed=False
#         )
#
#         # Bu yerda emailga yuborish logikasi bo‘ladi
#         # send_email(user.email, new_code)
#
#         return Response({
#             "success": True,
#             "message": "Yangi tasdiqlash kodi emailga yuborildi",
#             "expiration_time": expiration_time
#         }, status=status.HTTP_200_OK)
