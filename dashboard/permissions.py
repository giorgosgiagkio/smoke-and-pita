from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


# ===================================
# OWNER PERMISSION
# ===================================

def is_owner(user):

    return (
        user.is_authenticated
        and user.is_active
        and user.groups.filter(name='Owner').exists()
    )


# ===================================
# OWNER REQUIRED DECORATOR
# ===================================

def owner_required(view_func):

    @login_required(login_url='login')
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not is_owner(request.user):

            raise PermissionDenied(
                'You do not have permission to access the owner dashboard.'
            )

        return view_func(request, *args, **kwargs)

    return wrapper