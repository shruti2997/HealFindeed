from .models import Admin, Agent, Customer


ROLE_CONTEXT_MAP = {
    'ADMIN': (Admin, 'admin_id'),
    'AGENT': (Agent, 'agent_id'),
    'CUSTOMER': (Customer, 'customer_id'),
}


def current_healfindeed_user(request):
    user_id = request.session.get('hf_user_id')
    role_name = (request.session.get('hf_role') or '').upper()
    if not user_id or role_name not in ROLE_CONTEXT_MAP:
        return {'hf_user': None, 'hf_role': None}

    model_cls, pk_field = ROLE_CONTEXT_MAP[role_name]
    try:
        user = model_cls.objects.get(**{pk_field: user_id, 'is_active': True})
        return {'hf_user': user, 'hf_role': role_name}
    except model_cls.DoesNotExist:
        request.session.flush()
        return {'hf_user': None, 'hf_role': None}
