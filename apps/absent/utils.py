
def get_responder(request):
	"""
		获取审批者
	:param request:
	:return:
	"""
	user = request.user
		# 如果是部门leader
	if user.department.leader.uid == user.uid:
		if user.department.name == '董事会':
			responder = None
		else:
			responder = user.department.manager
	else:
		# 不是部门leader， 只是普通员工
		responder = user.department.leader

	return responder