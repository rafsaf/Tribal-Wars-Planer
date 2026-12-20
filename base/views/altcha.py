# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from django.http import HttpRequest, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from base.altcha import create_altcha_challenge


@require_GET
@never_cache
def altcha_challenge(request: HttpRequest) -> JsonResponse:
    return JsonResponse(create_altcha_challenge())
