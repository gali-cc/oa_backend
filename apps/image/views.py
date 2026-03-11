import os.path

from django.conf import settings
from rest_framework.response import Response
from rest_framework.views import APIView
from .serializers import UploadImageSerializer
from shortuuid import uuid


# Create your views here.
class UploadImageView(APIView):
    def post(self, request):
        serializer = UploadImageSerializer(data=request.data)
        if serializer.is_valid():
            file = serializer.validated_data.get('image')
            filename = uuid() + os.path.splitext(file.name)[-1]
            path = settings.MEDIA_ROOT / filename
            try:
                with open(path, 'wb+') as fp:
                    for chunk in file.chunks():
                        fp.write(chunk)
            except Exception as e:
                print(e)
                return Response(data={
                    "errno": 1,  # 只要不等于0就行
                    "message": "图片保存失败"
                })

            #   /media/xxxx.png
            file_url = settings.MEDIA_URL + filename
            return Response(data={
                "errno": 0,  # 注意：值是数字，不能是字符串
                "data": {
                    "url": file_url,  # 图片src ，必须
                    "alt": "",  # 图片描述文字，非必须
                    "href": file_url  # 图片的链接，非必须
                }
            })
        else:
            print(serializer.errors)
            return Response(data={
                "errno": 1,  # 只要不等于0就行
                "message": list(serializer.errors.values())[0][0]
            })
