from fastapi import APIRouter, HTTPException, Request, UploadFile, File
from app.utils.workflow_helper import (
    get_file_upload_url_helper, 
    proxy_upload_helper, 
    calculate_dynamic_cost_helper
)

router = APIRouter()

@router.get("/get_file_upload_url")
async def get_file_upload_url(request: Request):
    try:
        # FastAPI's request.query_params returns an immutable dict-like object
        params = dict(request.query_params)
        return await get_file_upload_url_helper(params)
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/proxy_upload")
async def proxy_upload(file: UploadFile = File(...)):
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="O nome do arquivo enviado é inválido ou vazio.")
        
        file_content = await file.read()
        if not file_content:
            raise HTTPException(status_code=400, detail="O arquivo enviado está vazio.")
            
        content_type = file.content_type or "application/octet-stream"
        
        return await proxy_upload_helper(file.filename, file_content, content_type)
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=400, detail=f"Erro no processamento do upload por proxy: {str(e)}")

@router.post("/calculate_dynamic_cost")
async def calculate_dynamic_cost(request: Request):
    try:
        payload = await request.json()
        return await calculate_dynamic_cost_helper(payload)
    except Exception as e:
        if isinstance(e, HTTPException): raise e
        raise HTTPException(status_code=400, detail=f"Erro ao calcular custo dinâmico: {str(e)}")


