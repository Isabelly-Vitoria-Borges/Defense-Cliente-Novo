from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from typing import Optional
import service
import image as img_service
import math

app = FastAPI(title="Defense Client")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def serve_frontend():
    return FileResponse("defense.html")

PAGE_SIZE = 250

def _normalize_person(p: dict) -> dict:
    b = p.get("baseInfo") or p
    first = b.get("firstName") or ""
    last  = b.get("lastName")  or ""
    name  = f"{first} {last}".strip() or b.get("orgName") or ""
    return {
        "id":         b.get("personId") or b.get("orgCode"),
        "name":       name,
        "email":      b.get("email")    or "",
        "role":       b.get("department") or b.get("companyName") or "",
        "phone":      b.get("tel")      or "",
        "status":     b.get("status")   or "Ativo",
        "image":      b.get("facePicture") or "",
        "document":   b.get("sourceId") or "",
        "orgCode":    b.get("orgCode")  or "",
        "orgName":    b.get("orgName")  or "",
        "sourceType": b.get("sourceType") or "1",
        "sourceId":   b.get("sourceId") or "",
        "associateId":b.get("associateId") or "",
    }

@app.get("/debug-orgs")
def debug_orgs():
    results = {}
    endpoints = [
        "/acs/org/tree",
        "/acs/org",
        "/acs/person-group/tree",
        "/acs/org/list",
        "/acs/person-group/list",
    ]
    for endpoint in endpoints:
        try:
            r = service.get(endpoint)
            j = r.json()
            results[endpoint] = j
            print(f"{endpoint}:", str(j)[:500])
        except Exception as e:
            results[endpoint] = str(e)
    return results

@app.get("/pessoas")
def list_people(page: int = 1, page_size: int = PAGE_SIZE):
    params = {
        "pageNum":  page,
        "pageSize": page_size,
        "orgCode":      "001",
        "containChild": 1,
    }
    res = service.get("/acs/person/page", params=params)
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    raw = res.json()
    print("=" * 60)
    print("RAW DEFENSE RESPONSE:", str(raw)[:3000])
    print("=" * 60)

    data  = raw.get("data") or {}
    items = data.get("pageData") or []
    total = (
        data.get("totalCount")
        or data.get("total")
        or data.get("totalElements")
        or len(items)
    )

    return {
        "items":       [_normalize_person(p) for p in items],
        "total":       total,
        "page":        page,
        "page_size":   page_size,
"total_pages": math.ceil(int(total) / page_size) if page_size else 1,    }

@app.post("/pessoas")
async def add_person(
    orgName:       str                  = Form(...),
    parentOrgCode: str                  = Form("001"),
    remark:        str                  = Form(""),
    roleIds:       str                  = Form(""),
    sourceType:    str                  = Form("1"),
    sourceId:      str                  = Form(""),
    associateId:   str                  = Form(""),
    photo:         Optional[UploadFile] = File(None),
):
    image_b64 = None
    if photo:
        raw = await photo.read()
        image_b64 = img_service.image_bytes_to_base64(raw)
    body = {
        "parentOrgCode": parentOrgCode,
        "orgName":       orgName,
        "remark":        remark,
        "roleIds":       [r.strip() for r in roleIds.split(",") if r.strip()],
        "sourceType":    sourceType,
        "sourceId":      sourceId,
        "associateId":   associateId,
    }
    if image_b64:
        body["image"] = image_b64
    res = service.post("/acs/person-group", body)
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()

@app.put("/pessoas/{org_code}")
async def update_person(
    org_code:    str,
    orgName:     str                  = Form(...),
    remark:      str                  = Form(""),
    roleIds:     str                  = Form(""),
    sourceType:  str                  = Form("1"),
    sourceId:    str                  = Form(""),
    associateId: str                  = Form(""),
    photo:       Optional[UploadFile] = File(None),
):
    image_b64 = None
    if photo:
        raw = await photo.read()
        image_b64 = img_service.image_bytes_to_base64(raw)
    body = {
        "orgName":     orgName,
        "remark":      remark,
        "roleIds":     [r.strip() for r in roleIds.split(",") if r.strip()],
        "sourceType":  sourceType,
        "sourceId":    sourceId,
        "associateId": associateId,
    }
    if image_b64:
        body["image"] = image_b64
    res = service.put(f"/acs/person-group/{org_code}", body)
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()

@app.delete("/pessoas/{org_code}")
def remove_person(org_code: str, mode: str = "1"):
    res = service.delete(f"/acs/person-group/{org_code}", params={"mode": mode})
    if not res.ok:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return {"ok": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)