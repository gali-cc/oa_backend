import random
from django.core.management.base import BaseCommand
from django.db import transaction
from apps.oa_auth.models import OAUser, OADepartment


class Command(BaseCommand):
    help = "初始化普通员工（不重复，可重复执行）"

    @transaction.atomic
    def handle(self, *args, **options):
        # ======================
        # 1. 获取可分配部门（不含董事会）
        # ======================
        departments = OADepartment.objects.exclude(name='董事会')

        if not departments.exists():
            self.stdout.write(self.style.ERROR("❌ 未找到可用部门，请先初始化部门"))
            return

        # ======================
        # 2. 姓名池（自然一点）
        # ======================
        surnames = ['张', '李', '王', '赵', '刘', '陈', '杨', '黄', '周', '吴']
        given_names = ['晨', '宇', '涛', '敏', '磊', '娜', '杰', '婷', '浩', '欣', '然', '佳']

        # ======================
        # 3. 创建员工
        # ======================
        target_count = 10
        created_count = 0

        for i in range(target_count):
            email = f"employee{i}@oa.com"

            # 幂等：存在就跳过
            if OAUser.objects.filter(email=email).exists():
                continue

            realname = random.choice(surnames) + random.choice(given_names)
            department = random.choice(departments)

            user = OAUser(
                email=email,
                realname=realname,
                department=department,
                is_staff=True,
            )
            user.set_password('111111')
            user.save()

            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"✅ 员工初始化完成，新建 {created_count} 人")
        )
