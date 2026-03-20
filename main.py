from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from typing import Optional
import time
import service
import image as img_service

app = FastAPI(title="Defense Client")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    print(f"[422 ERROR] Detalhes: {exc.errors()}")
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

@app.get("/")
def serve_frontend():
    return FileResponse("defense.html")


# ── LISTAR pessoas ────────────────────────────────────────────────
@app.get("/foto")
def get_photo(url: str):
    """Proxy para buscar foto do Defense com autenticação."""
    import requests as req
    from fastapi.responses import Response
    from token_service import get_token
    try:
        r = req.get(url, headers={"X-Subject-Token": get_token()}, verify=False, timeout=10)
        if r.ok:
            return Response(content=r.content, media_type=r.headers.get("content-type", "image/jpeg"))
    except Exception as e:
        print(f"[Foto] Erro: {e}")
    return Response(status_code=404)


# ── LISTAR pessoas ────────────────────────────────────────────────
@app.get("/pessoas")
def list_people(page: int = 1, pageSize: int = 20, orgCode: str = "001"):
    res = service.get("/acs/person/page", params={
        "page":         page,
        "pageSize":     pageSize,
        "orgCode":      orgCode,
        "containChild": "0",
        "personId":     "",
        "personName":   "",
        "liftGroupId":  "",
        "cardNo":       "",
    })
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    raw = res.json()
    print(f"[Defense] /acs/person/page: {str(raw)[:400]}")

    if isinstance(raw, list):
        data = raw
    elif isinstance(raw, dict):
        inner = raw.get("data") or {}
        if isinstance(inner, list):
            data = inner
        elif isinstance(inner, dict):
            data = (
                inner.get("pageData")
                or inner.get("list")
                or inner.get("rows")
                or inner.get("records")
                or inner.get("data")
                or []
            )
        else:
            data = []
    else:
        data = []

    return data


# ── LISTAR pessoas ────────────────────────────────────────────────
@app.get("/pessoas")
def list_people(page: int = 1, pageSize: int = 20, orgCode: str = "001"):
    res = service.get("/acs/person/page", params={
        "page":         page,
        "pageSize":     pageSize,
        "orgCode":      orgCode,
        "containChild": "0",
        "personId":     "",
        "personName":   "",
        "liftGroupId":  "",
        "cardNo":       "",
    })
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    raw = res.json()
    print(f"[Defense] /acs/person/page: {str(raw)[:400]}")

    # Defense retorna: { code, data: { pageData: [...] } }
    if isinstance(raw, list):
        data = raw
    elif isinstance(raw, dict):
        inner = raw.get("data") or {}
        if isinstance(inner, list):
            data = inner
        elif isinstance(inner, dict):
            data = (
                inner.get("pageData")
                or inner.get("list")
                or inner.get("rows")
                or inner.get("records")
                or inner.get("data")
                or []
            )
        else:
            data = []
    else:
        data = []

    return data


# ── ADICIONAR pessoa ──────────────────────────────────────────────
@app.post("/pessoas")
async def add_person(
    name:       str                   = Form(...),
    lastname:   str                   = Form(""),
    email:      str                   = Form(""),
    tel:        str                   = Form(""),
    gender:     str                   = Form("0"),
    address:    str                   = Form(""),
    idType:     str                   = Form("0"),
    idNo:       str                   = Form(""),
    company:    str                   = Form(""),
    department: str                   = Form(""),
    position:   str                   = Form(""),
    remark:     str                   = Form(""),
    orgCode:    str                   = Form("001"),
    photo:      Optional[UploadFile]  = File(None),
):
    image_b64 = None
    if photo and photo.filename:
        raw_bytes = await photo.read()
        image_b64 = img_service.image_bytes_to_base64(raw_bytes)

    person_id = str(int(time.time() * 1000))[-8:]

    body = {
        "baseInfo": {
            "personId":    person_id,
            "firstName":   name,
            "lastName":    lastname,
            "gender":      gender,
            "orgCode":     orgCode,
            "orgCodes":    [orgCode],
            "email":       email,
            "tel":         tel,
            "remark":      remark,
            "source":      "0",
            "sourceType":  "1",
            "sourceId":    "",
            "associateId": "",
            "facePictures": [image_b64] if image_b64 else [],
        },
        "extensionInfo": {
            "nickName":      "",
            "address":       address,
            "idType":        idType,
            "idNo":          idNo,
            "nationalityId": "9999",
            "birthday":      "",
            "companyName":   company,
            "department":    department,
            "position":      position,
        },
        "userDefineFields": [],
        "residentInfo": {"houseHolder": "0", "sipId": "", "vdpUser": "0"},
        "authenticationInfo": {
            "combinationPassword": "", "cards": [], "fingerprints": [],
            "startTime": "1685980800", "endTime": "2001686399",
        },
        "accessInfo": {"accessType": "0", "guestUseTimes": "200", "passageRuleIds": []},
        "faceComparisonInfo": {"enableFaceComparisonGroup": "0", "faceComparisonGroupId": ""},
        "entranceInfo": {"parkingSpaceQuotas": [], "vehicles": []},
    }

    res = service.post("/acs/person", body)
    print(f"[Defense] ADD {res.status_code}: {res.text[:300]}")
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


# ── ATUALIZAR pessoa ──────────────────────────────────────────────
@app.put("/pessoas/{person_id}")
async def update_person(
    person_id:  str,
    name:       str                   = Form(...),
    lastname:   str                   = Form(""),
    email:      str                   = Form(""),
    tel:        str                   = Form(""),
    gender:     str                   = Form("0"),
    address:    str                   = Form(""),
    idType:     str                   = Form("0"),
    idNo:       str                   = Form(""),
    company:    str                   = Form(""),
    department: str                   = Form(""),
    position:   str                   = Form(""),
    remark:     str                   = Form(""),
    orgCode:    str                   = Form("001"),
    photo:      Optional[UploadFile]  = File(None),
):
    image_b64 = None
    if photo and photo.filename:
        raw_bytes = await photo.read()
        image_b64 = img_service.image_bytes_to_base64(raw_bytes)

    body = {
        "baseInfo": {
            "personId":    person_id,
            "firstName":   name,
            "lastName":    lastname,
            "gender":      gender,
            "orgCode":     orgCode,
            "orgCodes":    [orgCode],
            "email":       email,
            "tel":         tel,
            "remark":      remark,
            "source":      "0",
            "facePictures": [image_b64] if image_b64 else [],
        },
        "extensionInfo": {
            "nickName":      "",
            "address":       address,
            "idType":        idType,
            "idNo":          idNo,
            "nationalityId": "9999",
            "birthday":      "",
            "companyName":   company,
            "department":    department,
            "position":      position,
        },
        "userDefineFields": [],
        "residentInfo": {"houseHolder": "0", "sipId": "", "vdpUser": "0"},
        "authenticationInfo": {
            "combinationPassword": "", "cards": [], "fingerprints": [],
            "combinationPasswordChanged": "0",
            "startTime": "1685980800", "endTime": "2001686399",
        },
        "accessInfo": {"accessType": "0", "guestUseTimes": "200", "passageRuleIds": []},
        "faceComparisonInfo": {"enableFaceComparisonGroup": "0", "faceComparisonGroupIds": []},
        "entranceInfo": {"parkingSpaceQuotas": [], "vehicles": []},
    }

    res = service.put(f"/acs/person/{person_id}", body)
    print(f"[Defense] UPDATE {res.status_code}: {res.text[:300]}")
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


# ── DELETAR pessoa ────────────────────────────────────────────────
@app.delete("/pessoas/{person_id}")
def remove_person(person_id: str):
    res = service.post("/acs/person/delete/batch", {
        "personIds": [person_id],
        "mode": "1"
    })
    print(f"[Defense] DELETE {res.status_code}: {res.text[:300]}")
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)