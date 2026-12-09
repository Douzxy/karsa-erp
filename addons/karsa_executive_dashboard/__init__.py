from . import models


def post_init_set_home_dashboard(env):
    action = env.ref(
        "karsa_executive_dashboard.action_karsa_executive_dashboard",
        raise_if_not_found=False,
    )
    admin = env.ref("base.user_admin", raise_if_not_found=False)
    if action and admin:
        admin.sudo().write({"action_id": action.id})
