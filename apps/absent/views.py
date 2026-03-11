from rest_framework import viewsets, status
from rest_framework import mixins
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Absent, AbsentType, AbsentStatusChoices
from .serializers import AbsentSerializer, AbsentTypeSerializer
from apps.oa_auth.serializers import OAUserSerializer
from .utils import get_responder


# Create your views here.
# 1. 发起考勤（create）
# 2. 处理考勤（update）
# 3. 查看自己的考勤列表（list?who=my）
# 4. 查看下属的考勤列表（list?who=sub）

class AbsentViewSet(mixins.CreateModelMixin,
                    mixins.UpdateModelMixin,
                    mixins.ListModelMixin,
                    viewsets.GenericViewSet):
    queryset = Absent.objects.all()
    serializer_class = AbsentSerializer

    def update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return super().update(request, *args, **kwargs)

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        who = request.query_params.get('who')
        if who and who == 'sub':
            #   获取下属请假列表(审批人是自己)
            result = queryset.filter(responder=request.user)
        else:
            # 获取自己的请假列表（申请人是自己）
            result = queryset.filter(requester=request.user)

        # 分页处理
        page = self.paginate_queryset(result)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            # get_paginated_response包含总数据和上一页url
            return self.get_paginated_response(serializer.data)

        serializer = self.serializer_class(result, many=True)
        return Response(data=serializer.data, status=status.HTTP_200_OK)


# 获取请假类型
class AbsentTypeView(APIView):
    def get(self, request, *args, **kwargs):
        types = AbsentType.objects.all()
        serializer = AbsentTypeSerializer(types, many=True)
        return Response(data=serializer.data, status=status.HTTP_200_OK)


# 显示审批者
class ResponderView(APIView):
    def get(self, request, *args, **kwargs):
        responder = get_responder(request)
        serializer = OAUserSerializer(responder)
        return Response(data=serializer.data, status=status.HTTP_200_OK)
