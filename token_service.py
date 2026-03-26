import requests
import hashlib
import time
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── Configurações do servidor Defense ────────────────────────────
HOST        = "10.100.61.131"
PORT        = 443
USERNAME    = "system"
PASSWORD    = "Bsln@456"
MAC         = "C8:D9:D2:16:AF:F6"
CLIENT_TYPE = "WINPC_V2"
USER_TYPE   = "0"

AUTH_URL = f"https://{HOST}:{PORT}/brms/api/v1.0"
BASE_URL = f"https://{HOST}:{PORT}/obms/api/v1.1"

# ── Cache do token (Desafio Bônus) ────────────────────────────────
_token: str | None = None
_token_expiry: float = 0
TOKEN_TTL = 1800  # 30 min


def get_token() -> str:
    global _token, _token_expiry
    if _token and time.time() < (_token_expiry - 60):
        return _token
    _token = _do_login()
    _token_expiry = time.time() + TOKEN_TTL
    print("[TokenService] Token obtido com sucesso!")
    return _token


def invalidate_token():
    global _token, _token_expiry
    _token = None
    _token_expiry = 0


def _md5(value: str) -> str:
    return hashlib.md5(value.encode()).hexdigest()


def _make_signature(password: str, username: str, realm: str, random_key: str) -> str:
    """
    Fórmula exata do Postman:
    temp1 = MD5(password)
    temp2 = MD5(username + temp1)
    temp3 = MD5(temp2)
    temp4 = MD5(username + ":" + realm + ":" + temp3)
    signature = MD5(temp4 + ":" + randomKey)
    """
    temp1 = _md5(password)
    temp2 = _md5(username + temp1)
    temp3 = _md5(temp2)
    temp4 = _md5(username + ":" + realm + ":" + temp3)
    signature = _md5(temp4 + ":" + random_key)
    return signature


def _do_login() -> str:
    # ── STEP 1: First Login → recebe realm, randomKey, publickey ──
    print("[TokenService] First Login...")
    r1 = requests.post(
        f"{AUTH_URL}/accounts/authorize",
        json={"userName": USERNAME, "ipAddress": "", "clientType": CLIENT_TYPE},
        verify=False, timeout=10,
    )
    print(f"[TokenService] First Login status: {r1.status_code}")

    # 401 é esperado — Defense manda realm + randomKey junto
    if r1.status_code not in (200, 401):
        raise RuntimeError(f"First Login falhou ({r1.status_code}): {r1.text[:300]}")

    d1 = r1.json()
    realm      = d1.get("realm", "")
    random_key = d1.get("randomKey", "")
    public_key = d1.get("publickey") or d1.get("publicKey", "")

    print(f"[TokenService] realm:     {realm}")
    print(f"[TokenService] randomKey: {random_key}")

    if not random_key:
        raise RuntimeError(f"First Login não retornou randomKey: {d1}")

    # ── STEP 2: Gera signature com a fórmula exata do Postman ─────
    signature = _make_signature(PASSWORD, USERNAME, realm, random_key)
    print(f"[TokenService] Signature: {signature}")

    # ── STEP 3: Second Login ──────────────────────────────────────
    r2 = requests.post(
        f"{AUTH_URL}/accounts/authorize",
        json={
            "mac":         MAC,
            "signature":   signature,
            "userName":    USERNAME,
            "randomKey":   random_key,
            "publicKey":   public_key,
            "encryptType": "MD5",
            "ipAddress":   "",
            "clientType":  CLIENT_TYPE,
            "userType":    USER_TYPE,
        },
        verify=False, timeout=10,
    )
    print(f"[TokenService] Second Login status: {r2.status_code}")
    print(f"[TokenService] Second Login resposta: {r2.text[:200]}")
    r2.raise_for_status()
    d2 = r2.json()

    token = (
        d2.get("token")
        or d2.get("accessToken")
        or d2.get("data", {}).get("token")
    )
    if not token:
        raise RuntimeError(f"Second Login não retornou token: {d2}")
    return token