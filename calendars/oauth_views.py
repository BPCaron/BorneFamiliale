import time

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.crypto import constant_time_compare
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .exceptions import (
    CalendarAccountAlreadyLinkedError,
    CalendarAccountEmailConflictError,
    GoogleServiceUnavailableError,
    InvalidGoogleCodeError,
    InvalidGoogleTokenError,
    MissingGoogleScopesError,
)
from .services.accounts import connect_google_account
from .services.google_oauth import (
    exchange_google_code,
    get_google_authorization_url,
    verify_google_id_token,
)

# Parcours : connect → Google → callback → result
#
# Le callback redirige toujours vers result : le code d'autorisation ne reste
# ainsi ni dans la barre d'adresse, ni dans l'historique du navigateur.

# Demande en cours : state, code_verifier, nonce et heure de création.
REQUEST_SESSION_KEY = "google_oauth_request"
# Résultat affiché par google_result : message et code HTTP.
RESULT_SESSION_KEY = "google_oauth_result"

# Temps accordé pour terminer la connexion chez Google, en secondes.
REQUEST_MAX_AGE = 10 * 60


@login_required
@require_GET
@never_cache
def google_connect(request):
    authorization_url, state, code_verifier, nonce = get_google_authorization_url()

    request.session.pop(RESULT_SESSION_KEY, None)
    request.session[REQUEST_SESSION_KEY] = {
        "state": state,
        "code_verifier": code_verifier,
        "nonce": nonce,
        "created_at": time.time(),
    }

    return redirect(authorization_url)


@login_required
@require_GET
@never_cache
def google_callback(request):
    message, status = _process_callback(request)
    request.session[RESULT_SESSION_KEY] = {"message": message, "status": status}

    return redirect("google_oauth:result")


@login_required
@require_GET
@never_cache
def google_result(request):
    result = request.session.get(RESULT_SESSION_KEY) or {
        "message": "Aucune connexion Google récente.",
        "status": 404,
    }

    return render(
        request,
        "calendars/google_result.html",
        {"message": result["message"], "success": result["status"] == 200},
        status=result["status"],
    )


def _process_callback(request) -> tuple[str, int]:
    """Traite la réponse de Google. Renvoie le message à afficher et le code HTTP."""
    oauth_request = request.session.get(REQUEST_SESSION_KEY)
    received_state = request.GET.get("state", "")

    # Un state inconnu ne vient pas de notre demande : elle reste en attente.
    if not oauth_request or not constant_time_compare(received_state, oauth_request["state"]):
        return "État OAuth invalide.", 400

    # Une demande ne sert qu'une fois, même refusée, expirée ou en erreur.
    # Le state, le code_verifier et le nonce sont donc retirés ensemble.
    del request.session[REQUEST_SESSION_KEY]

    if time.time() - oauth_request["created_at"] > REQUEST_MAX_AGE:
        return "La demande de connexion a expiré.", 400

    if request.GET.get("error"):
        return "Autorisation Google refusée.", 400

    code = request.GET.get("code")

    if not code:
        return "Code d'autorisation manquant.", 400

    try:
        credentials = exchange_google_code(
            code=code,
            state=oauth_request["state"],
            code_verifier=oauth_request["code_verifier"],
        )

        account_data = verify_google_id_token(
            credentials=credentials,
            nonce=oauth_request["nonce"],
        )

        if not credentials.refresh_token:
            return "Google n'a pas fourni de jeton de renouvellement.", 400

        account = connect_google_account(
            user=request.user,
            account_data=account_data,
            refresh_token=credentials.refresh_token,
        )

    except MissingGoogleScopesError:
        return (
            "Certaines autorisations Google nécessaires au fonctionnement "
            "de la borne sont manquantes.",
            403,
        )

    except InvalidGoogleCodeError:
        return "Le code d'autorisation Google est expiré ou déjà utilisé.", 400

    except InvalidGoogleTokenError:
        return "Impossible de valider votre identité Google.", 403

    except GoogleServiceUnavailableError:
        return "Le service Google est temporairement indisponible.", 503

    except CalendarAccountAlreadyLinkedError:
        return "Ce compte Google est déjà associé à un autre utilisateur.", 409

    except CalendarAccountEmailConflictError:
        return "Un conflit existe avec cette adresse courriel.", 409

    return f"Le compte Google {account.email} est associé.", 200
