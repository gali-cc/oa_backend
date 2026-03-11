from rest_framework import serializers
from .models import Inform, InformRead
from apps.oa_auth.serializers import OAUserSerializer, OADepartmentSerializer
from apps.oa_auth.models import OADepartment


class InformReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = InformRead
        fields = '__all__'


class InformSerializer(serializers.ModelSerializer):
    author = OAUserSerializer(read_only=True)
    departments = OADepartmentSerializer(read_only=True, many=True)
    department_ids = serializers.ListField(write_only=True)
    #  reads = [] 返回为数量为0   即为未阅读状态， 有记录则为已阅读
    reads = InformReadSerializer(read_only=True, many=True)

    class Meta:
        model = Inform
        fields = '__all__'
        read_only_fields = ('public',)

    def create(self, validated_data):
        request = self.context.get('request')
        department_ids = validated_data.pop('department_ids')
        # department_ids = ['0', '1', '2']
        department_ids = list(map(lambda value: int(value), department_ids))
        if 0 in department_ids:
            # 0 代表通知为全部门通知
            inform = Inform.objects.create(public=True, author=request.user, **validated_data)
        else:
            departments = OADepartment.objects.filter(id__in=department_ids).all()
            inform = Inform.objects.create(public=False, author=request.user, **validated_data)
            inform.departments.set(departments)
            inform.save()

        return inform


class ReadInformSerializer(serializers.Serializer):
    inform_pk = serializers.IntegerField(error_messages={'required': '请传入inform的id！'})
