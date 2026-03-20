import requests
import urllib3
from token_service import get_token, invalidate_token, BASE_URL

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def _headers() -> dict:
    # Defense usa X-Subject-Token (não Bearer!)
    return {
        "X-Subject-Token": get_token(),
        "Content-Type":    "application/json",
    }


def _request(method: str, endpoint: str, data: dict = None, params: dict = None, retry=True):
    """Executa requisição com retry automático em 401."""
    fn     = getattr(requests, method)
    kwargs = {"headers": _headers(), "verify": False, "timeout": 15}
    if data   is not None: kwargs["json"]   = data
    if params is not None: kwargs["params"] = params

    response = fn(f"{BASE_URL}{endpoint}", **kwargs)

    if response.status_code == 401 and retry:
        invalidate_token()
        return _request(method, endpoint, data, params, retry=False)

    return response


def get(endpoint: str, params: dict = None):
    return _request("get", endpoint, params=params)

def post(endpoint: str, data: dict):
    return _request("post", endpoint, data=data)

def put(endpoint: str, data: dict):
    return _request("put", endpoint, data=data)

def delete(endpoint: str, params: dict = None):
    return _request("delete", endpoint, params=params)
