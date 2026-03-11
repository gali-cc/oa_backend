from rest_framework import serializers, exceptions
from .models import Absent, AbsentType, AbsentStatusChoices
from apps.oa_auth.serializers import OAUserSerializer
from .utils import get_responder


class AbsentTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AbsentType
        fields = '__all__'


class AbsentSerializer(serializers.ModelSerializer):
    # read_only : ORM序列化成字典用到
    # write_only: data进行校验时候用到
    absent_type = AbsentTypeSerializer(read_only=True)
    absent_type_id = serializers.IntegerField(write_only=True)
    requester = OAUserSerializer(read_only=True)
    responder = OAUserSerializer(read_only=True)

    class Meta:
        model = Absent
        fields = '__all__'

    # 验证absent_type_id是否在数据库中存在
    def validate_absent_type_id(self, value):
        if not AbsentType.objects.filter(pk=value).exists():
            raise serializers.ValidationError('考勤类型不存在！')
        return value

    def create(self, validated_data):
        request = self.context['request']
        user = request.user
        # 获取审批者
        # 如果是部门leader
        responder = get_responder(request)

        # 董事会的leader， 请假直接通过
        if responder is None:
            validated_data['status'] = AbsentStatusChoices.PASS
        else:
            validated_data['status'] = AbsentStatusChoices.AUDITING

        return Absent.objects.create(**validated_data, requester=user, responder=responder)

    def update(self, instance, validated_data):
        if instance.status != AbsentStatusChoices.AUDITING:
            raise exceptions.APIException(detail="不能修改已经确定的请假数据")

        request = self.context['request']
        user = request.user
        if instance.responder.uid != user.uid:
            raise exceptions.AuthenticationFailed("你无权处理该考勤！")

        instance.status = validated_data['status']
        instance.response_content = validated_data['response_content']
        instance.save()
        return instance
