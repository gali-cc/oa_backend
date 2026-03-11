from django.db import models

from apps.oa_auth.models import OAUser, OADepartment


# Create your models here.
class Inform(models.Model):
    title = models.CharField(max_length=100)
    content = models.TextField()
    created_time = models.DateTimeField(auto_now_add=True)
    # 前端上传的departments列表中， 包含0， 就认为通知所有部门可见
    public = models.BooleanField(default=False)
    author = models.ForeignKey(OAUser, models.CASCADE,
                               related_name='informs', related_query_name='inform')
    departments = models.ManyToManyField(OADepartment,
                                         related_name='informs', related_query_name='inform')

    class Meta:
        db_table = 'oa_inform'
        ordering = ['-created_time']


class InformRead(models.Model):
    inform = models.ForeignKey(Inform, on_delete=models.CASCADE,
                               related_name='reads', related_query_name='read')
    user = models.ForeignKey(OAUser, on_delete=models.CASCADE,
                             related_name='reads', related_query_name='read')
    read_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'oa_inform_read'
        # inform 和 user 必须唯一
        unique_together = ('inform', 'user')
