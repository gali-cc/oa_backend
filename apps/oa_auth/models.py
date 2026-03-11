# 重写User
# users/models.py

import shortuuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager

class UserStatusChoices(models.IntegerChoices):
    #已经激活
    ACTIVED = 1
    # 未激活
    UNACTIVE = 2
    # 被锁定
    LOCKED = 3


#  自定义 Manager
class OAUserManager(BaseUserManager):
    def create_user(self, email, realname, password=None, **extra_fields):
        if not email:
            raise ValueError("必须提供邮箱")
        email = self.normalize_email(email)
        user = self.model(email=email, realname=realname, **extra_fields)
        if password:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, realname, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("status", UserStatusChoices.ACTIVED)
        return self.create_user(email, realname, password, **extra_fields)

#  OAUser 模型
class OAUser(AbstractBaseUser, PermissionsMixin):
    uid = models.CharField(primary_key=True, default=shortuuid.uuid, max_length=22, editable=False)
    realname = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    telephone = models.CharField(max_length=20, blank=True)
    status = models.IntegerField(choices=UserStatusChoices.choices, default=UserStatusChoices.UNACTIVE)
    is_staff = models.BooleanField(default=False)   # admin管理， 建立保留（三方库可能会用到）
    is_active = models.BooleanField(default=True)  # Django 内部鉴权依赖，必须保留
    date_joined = models.DateTimeField(auto_now_add=True)
    department = models.ForeignKey(
        'OADepartment', null=True, blank=True, on_delete=models.SET_NULL, related_name='staffs'
    )

    objects = OAUserManager()

    # 登录字段
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["realname"]

    def __str__(self):
        return self.email

    class Meta:
        db_table = "oa_user"



class OADepartment(models.Model):
    name = models.CharField(max_length=100)
    intro = models.CharField(max_length=200, blank=True)
    leader = models.ForeignKey(OAUser, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="leader_department")
    manager = models.ForeignKey(OAUser, null=True, blank=True, on_delete=models.SET_NULL,
                                related_name="manager_department")

    def __str__(self):
        return self.name

    class Meta:
        db_table = "oa_department"
