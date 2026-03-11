import json
from datetime import datetime
from urllib import parse
import pandas as pd

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import HttpResponse
from django.urls import reverse
from rest_framework import status, exceptions, mixins
from rest_framework.generics import ListAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework.permissions import AllowAny

from apps.oa_auth.models import OADepartment, UserStatusChoices
from apps.oa_auth.serializers import OADepartmentSerializer, OAUserSerializer
from utils.aeser import AESCipher

from .serializers import ActiveStaffSerializer, AddStaffSerializer, StaffUploadSerializer
from .paginations import StaffListPagination
from .tasks import send_mail_task
from oa_backend.celery import debug_task

OAUser = get_user_model()

aes = AESCipher(settings.SECRET_KEY)


# Create your views here.

def send_active_email(request, email):
    """
    发送激活邮件
    :param email:
    :return:
    """

    token = aes.encrypt(email)
    #  /staff/active?token=xxxx
    active_path = reverse("staff:active_staff") + "?" + parse.urlencode({'token': token})
    # active_url = request.build_absolute_uri(active_path)
    # active_url = request.build_absolute_uri(active_path)
    active_url = settings.FRONTEND_URL + active_path
    message = f"请点击一下链接激活账号：{active_url}"
    # http://127.0.0.1:8000/staff/active?token=V0Iya6OtFPd4wFPBBM96etupAI9Hyk7lQ/0o/ikoyROsczshHy2UvyLa/qBGPi9R
    # 账号邮箱激活
    subject = f"【OA系统】账号激活"
    # 异步发送邮件
    send_mail_task.delay(email=email, subject=subject, message=message)


class DepartmentListView(ListAPIView):
    queryset = OADepartment.objects.all()
    serializer_class = OADepartmentSerializer


class StaffViewSet(GenericViewSet,
                   mixins.ListModelMixin,
                   mixins.CreateModelMixin,
                   mixins.UpdateModelMixin):
    queryset = OAUser.objects.all()
    pagination_class = StaffListPagination

    # 员工列表

    def get_serializer_class(self):
        if self.request.method in ['GET', 'PUT']:
            return OAUserSerializer
        else:
            return ActiveStaffSerializer

    def get_queryset(self):
        """
        返回员工列表逻辑：
        1. 如果是董事会， 返回所有员工
        2. 如果是部门leader， 返回部门的员工
        3. 不是董事会， 不是部门leader， 返回403Forbidden
        :return:
        """

        # 参数过滤员工
        department_id = self.request.query_params.get('department_id')
        realname = self.request.query_params.get('realname')
        date_joinded = self.request.query_params.getlist('date_joined[]')

        # print(self.request.query_params)
        queryset = self.queryset
        user = self.request.user
        if user.department.name != '董事会':
            if user.uid != user.department.leader.uid:
                raise exceptions.PermissionDenied()
            else:
                # 过滤部门员工
                queryset = queryset.filter(department_id=user.department.id)
        else:
            # 董事 根据部门id进行过滤
            if department_id:
                queryset = queryset.filter(department_id=department_id)

        if realname:
            queryset = queryset.filter(realname__icontains=realname)
        if date_joinded:
            # ['2025-12-03', '2026-01-15']
            try:
                start_date = datetime.strptime(date_joinded[0], '%Y-%m-%d')
                end_date = datetime.strptime(date_joinded[1], '%Y-%m-%d')
                queryset = queryset.filter(date_joined__range=(start_date, end_date))
            except Exception:
                pass

        return queryset.order_by("-date_joined").all()

    # 新增员工
    def create(self, request, *args, **kwargs):
        # 用的是视图集， 会自动把request放入context， APIView需要手动
        serializer = AddStaffSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            realname = serializer.validated_data.get('realname')
            email = serializer.validated_data.get('email')
            password = serializer.validated_data.get('password')

            user = OAUser.objects.create_user(realname=realname, email=email, password=password)
            department = request.user.department
            user.department = department
            user.save()

            send_active_email(request, email)

            return Response(status=status.HTTP_200_OK)

        else:
            return Response(data={'detail': list(serializer.errors.values())[0][0]}, status=status.HTTP_400_BAD_REQUEST)

    # 更新员工状态
    def update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return super().update(request, *args, **kwargs)


class ActiveStaffView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny, ]

    # def get(self, request, *args, **kwargs):
    #     return Response(status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        try:
            #  继承View 通过POST获取， 继承APIView通过data获取
            serializer = ActiveStaffSerializer(data=request.data)
            if serializer.is_valid():
                form_email = serializer.validated_data.get('email')
                user = serializer.validated_data.get('user')
                token = serializer.validated_data.get('token')

                token_email = aes.decrypt(token)
                # 校验表单上传的邮箱和token解密的邮箱是否相等
                if form_email != token_email:
                    return Response(data={'detail': '邮箱错误！'})

                # 设置用户账号为激活状态
                user.status = UserStatusChoices.ACTIVED
                user.save()
                return Response({'detail': '激活成功'}, status=status.HTTP_200_OK)
            else:
                detail = list(serializer.errors.values())[0][0]
                return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            print(e)
            return Response({"detail": "token错误！"}, status.HTTP_400_BAD_REQUEST)


class StaffDownloadView(APIView):
    def get(self, request):
        # /staff/downloads?pks=[x, y, z, ...]
        # 前端传的是 字符串形式的 JSON, 转成python列表
        pks = request.query_params.get('pks')
        try:
            pks = json.loads(pks)
        except Exception:
            return Response(data={"detail": "员工参数错误！"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            current_user = request.user
            queryset = OAUser.objects
            if current_user.department.name != '董事会':
                # 不是董事会， 又不是部门leader
                if current_user.uid != current_user.department.leader.uid:
                    return Response(data={"detail": "没有权限下载！"}, status=status.HTTP_403_FORBIDDEN)
                else:
                    # 部门leader自动过滤为本部门员工
                    queryset = queryset.filter(department_id=current_user.department_id)
            queryset = queryset.filter(pk__in=pks)
            result = queryset.values("realname", "email", "department__name", "date_joined", "status")
            staff_df = pd.DataFrame(list(result))
            staff_df = staff_df.rename(columns={"realname": "姓名", "email": "邮箱", "department__name": "部门",
                                                "date_joined": "入职日期", "status": "状态"})
            response = HttpResponse(content_type='application/xlsx')
            response['Content-Disposition'] = "attachment; filename=员工信息.xlsx"
            # 把staff_df写入Response中
            with pd.ExcelWriter(response) as writer:
                staff_df.to_excel(writer, sheet_name='员工信息')
            return response
        except Exception as e:
            print(e)
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class StaffUploadView(APIView):
    def post(self, request):
        serializer = StaffUploadSerializer(data=request.data)
        if serializer.is_valid():
            file = serializer.validated_data.get('file')
            current_user = request.user
            if current_user.department.name != '董事会' or current_user.uid != current_user.department.leader_id:
                return Response({"detail": "您没有权限访问！"}, status=status.HTTP_403_FORBIDDEN)

            staff_df = pd.read_excel(file)
            users = []
            for index, row in staff_df.iterrows():
                # 获取部门
                if current_user.department.name != '董事会':
                    department = current_user.department
                else:
                    try:
                        department = OADepartment.objects.filter(name=row['部门']).first()
                        if not department:
                            return Response({"detail": f"{row['部门']}不存在！"}, status=status.HTTP_400_BAD_REQUEST)
                    except Exception:
                        return Response({"detail": f"部门列不存在"}, status=status.HTTP_400_BAD_REQUEST)

                try:
                    email = row['邮箱']
                    realname = row['姓名']
                    password = "111111"
                    user = OAUser(email=email, realname=realname, department=department,
                                  status=UserStatusChoices.UNACTIVE)
                    user.set_password(password)
                    users.append(user)
                except Exception:
                    return Response({"detail": "请检查文件中邮箱、姓名、部门名称！"}, status=status.HTTP_400_BAD_REQUEST)

            # 原子操作（事务）
            try:
                with transaction.atomic():
                    # 统一把数据添加到数据库
                    OAUser.objects.bulk_create(users)
            except Exception:
                return Response({"detail": "员工数据添加错误！"}, status=status.HTTP_400_BAD_REQUEST)

            # 异步给美国员工发送邮件
            for user in users:
                send_active_email(request, user.email)

            return Response(status=status.HTTP_200_OK)

        else:
            detail = list(serializer.errors.values())[0][0]
            return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


class TestCeleryView(APIView):
    def get(self, request):
        # celery异步执行
        debug_task.delay()
        return Response({"detail": "=============异步任务启动==============="})
