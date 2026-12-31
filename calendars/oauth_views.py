from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.views.decorators.http import require_GET

from .services.google_oauth import get_google_authorization_url


@login_required
@require_GET
def google_connect(request):
    authorization_url, state, code_verifier = get_google_authorization_url()

    request.session["google_oauth_state"] = state
    request.session["google_oauth_code_verifier"] = code_verifier

    return redirect(authorization_url)