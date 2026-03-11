
from rest_framework import serializers, exceptions
from .models import OAUser, UserStatusChoices, OADepartment


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, max_length=20, min_length=6)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = OAUser.objects.filter(email=email).first()
            if not user:
                raise serializers.ValidationError("请输入正确的邮箱或密码！")
            if not user.check_password(password):
                raise serializers.ValidationError("请输入正确的邮箱或密码！")

            if user.status == UserStatusChoices.UNACTIVE:
                raise serializers.ValidationError("该用户尚未激活！")
            elif user.status == UserStatusChoices.LOCKED:
                raise serializers.ValidationError("该用户已被锁定， 请联系管理员！")
            # 节省查询次数， 把user放入attr
            attrs['user'] = user

        else:
            raise serializers.ValidationError("请输入邮箱和密码！")
        return attrs

class OADepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = OADepartment
        fields = '__all__'

class OAUserSerializer(serializers.ModelSerializer):

    department_info = OADepartmentSerializer(source='department', read_only=True)
    class Meta:
        model = OAUser
        exclude = ('password', 'groups', 'user_permissions')


class ResetPwdSerializer(serializers.Serializer):
    oldPwd = serializers.CharField(min_length=6, max_length=20, error_messages={"required": "更改密码， 需要旧密码！"})
    pwd1 = serializers.CharField(min_length=6, max_length=20)
    pwd2 = serializers.CharField(min_length=6, max_length=20)

    def validate(self, attrs):
        oldPwd = attrs.get('oldPwd')
        pwd1 = attrs.get('pwd1')
        pwd2 = attrs.get('pwd2')

        # 拿到视图传递的request对象
        user = self.context['request'].user
        if not user.check_password(oldPwd):
            raise exceptions.ValidationError("旧密码错误！")

        if pwd1 != pwd2:
            raise exceptions.ValidationError("两个新密码不一致！")

        return attrs