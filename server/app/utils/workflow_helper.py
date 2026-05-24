import os
import httpx
import logging
from fastapi import HTTPException
from typing import Optional
import uuid
import base64
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MU_API_KEY = os.getenv("MU_API_KEY")

OLLAMA_MODELS_SCHEMAS = {
    "ministral-3:14b-cloud": {
        "task_id": "ministral-3:14b-cloud",
        "task_name": "Ministral 3 14B (Ollama)",
        "input_schema": {
            "schemas": {
                "input_data": {
                    "endpoint_url": "ministral-3:14b-cloud",
                    "properties": {
                        "prompt": {
                            "description": "Prompt de texto para geração.",
                            "name": "prompt",
                            "title": "Prompt",
                            "type": "string"
                        },
                        "images_list": {
                            "description": "Lista de imagens locais ou remotas para análise visual.",
                            "name": "images_list",
                            "title": "Images",
                            "type": "array",
                            "field": "images_list",
                            "items": {
                                "type": "string"
                            },
                            "maxItems": 5
                        },
                        "system_prompt": {
                            "description": "System prompt opcional.",
                            "name": "system_prompt",
                            "title": "System Prompt",
                            "type": "string"
                        }
                    },
                    "required": ["prompt"],
                    "title": "Text",
                    "type": "object",
                    "x-order-properties": ["prompt", "images_list", "system_prompt"]
                }
            }
        }
    },
    "gemma4:31b-cloud": {
        "task_id": "gemma4:31b-cloud",
        "task_name": "Gemma 4 31B (Ollama)",
        "input_schema": {
            "schemas": {
                "input_data": {
                    "endpoint_url": "gemma4:31b-cloud",
                    "properties": {
                        "prompt": {
                            "description": "Prompt de texto para geração.",
                            "name": "prompt",
                            "title": "Prompt",
                            "type": "string"
                        },
                        "images_list": {
                            "description": "Lista de imagens locais ou remotas para análise visual.",
                            "name": "images_list",
                            "title": "Images",
                            "type": "array",
                            "field": "images_list",
                            "items": {
                                "type": "string"
                            },
                            "maxItems": 5
                        },
                        "system_prompt": {
                            "description": "System prompt opcional.",
                            "name": "system_prompt",
                            "title": "System Prompt",
                            "type": "string"
                        }
                    },
                    "required": ["prompt"],
                    "title": "Text",
                    "type": "object",
                    "x-order-properties": ["prompt", "images_list", "system_prompt"]
                }
            }
        }
    }
}

OLLAMA_RUNS_CACHE = {}  # run_id: {"node_id": node_id, "output": output_text}


async def get_api_key():
    api_key = MU_API_KEY
    if not api_key:
        raise HTTPException(status_code=400, detail="Setup MU_API_KEY in .env to be able to use Workflow")
    return api_key

async def proxy_request_helper(method: str, url: str, payload: Optional[dict] = None):
    api_key = await get_api_key()
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
    }

    async with httpx.AsyncClient() as client:
        try:
            if method.upper() == "GET":
                response = await client.get(url, headers=headers, timeout=60.0)
            elif method.upper() == "POST":
                response = await client.post(url, json=payload, headers=headers, timeout=60.0)
            elif method.upper() == "DELETE":
                response = await client.delete(url, headers=headers, timeout=60.0)
            else:
                raise HTTPException(status_code=405, detail=f"Method {method} not supported in proxy")

        except httpx.RequestError as e:
            logger.error(f"HTTPExt Request Error for {method} {url}: {e}")
            raise HTTPException(status_code=500, detail=f"Error contacting remote server: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error in proxy_request_helper for {method} {url}: {e}")
            raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

    try:
        if response.content:
            resp_json = response.json()
        else:
            resp_json = {}
    except ValueError:
        resp_json = {"detail": response.text or "Unknown error from remote server"}

    if response.status_code == 200:
        return resp_json
    else:
        error_detail = resp_json.get("detail", "Something went wrong")
        logger.warning(f"Remote server returned {response.status_code}: {error_detail}")
        raise HTTPException(status_code=response.status_code, detail=error_detail)

async def create_or_update_workflow(payload: dict):
    url = "https://api.muapi.ai/workflow/create"
    return await proxy_request_helper("POST", url, payload)

async def get_node_schemas_helper(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/node-schemas"
    schemas = await proxy_request_helper("GET", url)
    try:
        if isinstance(schemas, dict) and "categories" in schemas:
            text_cat = schemas["categories"].setdefault("text", {})
            models_dict = text_cat.setdefault("models", {})
            models_dict["ministral-3:14b-cloud"] = OLLAMA_MODELS_SCHEMAS["ministral-3:14b-cloud"]
            models_dict["gemma4:31b-cloud"] = OLLAMA_MODELS_SCHEMAS["gemma4:31b-cloud"]
    except Exception as e:
        logger.error(f"Erro ao injetar modelos Ollama nos schemas: {e}")
    return schemas

async def get_api_node_schemas_helper(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/api-node-schemas"
    return await proxy_request_helper("GET", url)

async def get_workflow_def_helper(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/get-workflow-def/{workflow_id}"
    return await proxy_request_helper("GET", url)

async def get_workflow_defs_helper():
    url = "https://api.muapi.ai/workflow/get-workflow-defs"
    return await proxy_request_helper("GET", url)

async def delete_workflow_def_by_id(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/delete-workflow-def/{workflow_id}"
    return await proxy_request_helper("DELETE", url)

async def update_workflow_name_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/update-name/{workflow_id}"
    return await proxy_request_helper("POST", url, payload)

async def run_workflow_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/run"
    return await proxy_request_helper("POST", url, payload)

async def get_run_status_helper(run_id: str):
    if run_id.startswith("ollama_"):
        # Retornar status do cache local
        run_data = OLLAMA_RUNS_CACHE.get(run_id)
        if not run_data:
            raise HTTPException(status_code=404, detail="Ollama run not found in local cache")
        
        node_id = run_data["node_id"]
        output_text = run_data["output"]
        
        return {
            "nodes": {
                node_id: [
                    {
                        "status": "completed",
                        "node_run_id": run_id,
                        "result": {
                            "id": f"res_{run_id}",
                            "outputs": [
                                {
                                    "type": "text",
                                    "value": output_text
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
    url = f"https://api.muapi.ai/workflow/run/{run_id}/status"
    return await proxy_request_helper("GET", url)

async def run_node_helper(workflow_id: str, node_id: str, payload: dict):
    model = payload.get("model")
    if model in ["ministral-3:14b-cloud", "gemma4:31b-cloud"]:
        return await run_ollama_node_local(workflow_id, node_id, payload)
        
    url = f"https://api.muapi.ai/workflow/{workflow_id}/node/{node_id}/run"
    return await proxy_request_helper("POST", url, payload)

async def download_image_as_base64(url: str) -> Optional[str]:
    if not url:
        return None
    
    # Se for uma imagem ja em formato data URI (base64)
    if url.startswith("data:image/"):
        try:
            if "," in url:
                return url.split(",")[1]
            return url
        except Exception:
            return None
            
    # Se for uma URL HTTP/HTTPS ou arquivo
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=30.0)
            if response.status_code == 200:
                return base64.b64encode(response.content).decode("utf-8")
        except Exception as e:
            logger.error(f"Erro ao baixar imagem {url} para o Ollama: {e}")
            return None
    return None

async def run_ollama_node_local(workflow_id: str, node_id: str, payload: dict):
    model = payload.get("model") # Ex: "gemma4:31b-cloud" ou "ministral-3:14b-cloud"
    logger.info(f"OLLAMA NODE RUN: workflow_id={workflow_id}, node_id={node_id}, model={model}")
    
    # 1. Conectar ao Ollama para listar modelos instalados
    installed_models = []
    async with httpx.AsyncClient() as client:
        try:
            tags_response = await client.get("http://127.0.0.1:11434/api/tags", timeout=10.0)
            if tags_response.status_code == 200:
                models_list = tags_response.json().get("models", [])
                installed_models = [m.get("name") for m in models_list if m.get("name")]
                logger.info(f"Ollama installed models found: {installed_models}")
        except httpx.ConnectError:
            raise HTTPException(
                status_code=503,
                detail="Não foi possível conectar ao Ollama local. Certifique-se de que o Ollama está rodando em http://127.0.0.1:11434 e tente novamente."
            )
        except Exception as e:
            logger.exception(f"Falha ao listar modelos do Ollama local em 127.0.0.1: {e}")
            
    # 2. Escolher o melhor modelo disponível
    ollama_model = None
    if installed_models:
        # Tentar correspondência exata (Ex: "gemma4:31b-cloud")
        if model in installed_models:
            ollama_model = model
        else:
            # Tentar versão sem "-cloud" (Ex: "gemma4:31b")
            model_without_cloud = model.replace("-cloud", "").replace(":cloud", "")
            if model_without_cloud in installed_models:
                ollama_model = model_without_cloud
            else:
                # Tentar correspondência parcial baseada no prefixo do nome do modelo (Ex: "gemma4" ou "ministral-3")
                base_name = model.split(":")[0] if ":" in model else model
                base_name_clean = base_name.replace("-cloud", "")
                
                # Tentar encontrar qualquer modelo instalado que comece com o nome base limpo
                for m_name in installed_models:
                    if m_name.startswith(base_name_clean) or base_name_clean in m_name:
                        ollama_model = m_name
                        break
                        
    # 3. Se não identificou nenhum modelo e não conseguiu listar, ou se não achou correspondência
    if not ollama_model:
        # Fallback padrão caso a listagem tenha falhado
        if model == "ministral-3:14b-cloud":
            ollama_model = "ministral-3:14b"
        else:
            ollama_model = "gemma4:31b"
            
        # Se listou mas não encontrou correspondência próxima, dá erro amigável informando os modelos instalados
        if installed_models:
            models_str = ", ".join(installed_models)
            raise HTTPException(
                status_code=400,
                detail=f"O modelo '{model}' não foi encontrado no seu Ollama local. Os modelos identificados foram: [{models_str}]. Por favor, crie uma tag/alias ou baixe o modelo correspondente."
            )
            
    logger.info(f"Ollama resolved model to run: {ollama_model}")
        
    params = payload.get("params", {})
    prompt = params.get("prompt", "")
    system_prompt = params.get("system_prompt", "")
    images_list = params.get("images_list", [])
    
    ollama_images = []
    if images_list:
        for img_url in images_list:
            if not img_url:
                continue
            if isinstance(img_url, str):
                b64_img = await download_image_as_base64(img_url)
                if b64_img:
                    ollama_images.append(b64_img)
    
    ollama_payload = {
        "model": ollama_model,
        "prompt": prompt,
        "stream": False
    }
    if system_prompt:
        ollama_payload["system"] = system_prompt
    if ollama_images:
        ollama_payload["images"] = ollama_images
        
    async with httpx.AsyncClient() as client:
        try:
            # Chamar o Ollama local na porta 11434
            response = await client.post(
                "http://127.0.0.1:11434/api/generate",
                json=ollama_payload,
                timeout=120.0
            )
        except httpx.ConnectError:
            raise HTTPException(
                status_code=503,
                detail="Não foi possível conectar ao Ollama local. Certifique-se de que o Ollama está rodando em http://127.0.0.1:11434 e tente novamente."
            )
        except Exception as e:
            raise HTTPException(
                status_code=500,
                detail=f"Erro de comunicação com o Ollama local em 127.0.0.1: {str(e)}"
            )
            
    if response.status_code == 404:
        # Modelo não encontrado no Ollama
        raise HTTPException(
            status_code=400,
            detail=f"O modelo '{ollama_model}' não foi encontrado no seu Ollama local. Por favor, baixe o modelo executando 'ollama run {ollama_model}' no terminal de sua máquina."
        )
    elif response.status_code != 200:
        raise HTTPException(
            status_code=response.status_code,
            detail=f"O Ollama local retornou erro {response.status_code}: {response.text}"
        )
        
    try:
        resp_json = response.json()
        generated_text = resp_json.get("response", "")
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erro ao processar resposta do Ollama local: {str(e)}"
        )
        
    # 1. Limpar tags de pensamento (<think>...</think>) se presentes (comum em modelos de raciocínio como DeepSeek R1)
    import re
    if generated_text:
        # Remover <think>...</think> (incluindo quebras de linha e conteúdo interno)
        generated_text = re.sub(r'<think>.*?</think>', '', generated_text, flags=re.DOTALL)
        
        # 2. Extração Inteligente de Conteúdo Útil (Bypass de conversações e introduções de IA)
        # Se o modelo gerou um bloco de código markdown (ex: ```json ... ``` ou ``` ... ```),
        # extraímos apenas o conteúdo de dentro do primeiro bloco para evitar introduções/explicações textuais
        # que quebram o parse nos nós subsequentes do workflow.
        markdown_block_match = re.search(r'```(?:json|xml|html|bash|python|javascript)?\s*(.*?)\s*```', generated_text, flags=re.DOTALL | re.IGNORECASE)
        if markdown_block_match:
            extracted_content = markdown_block_match.group(1).strip()
            if extracted_content:
                generated_text = extracted_content
        else:
            # Caso não tenha blocos markdown, apenas removemos espaços extras
            generated_text = generated_text.strip()
        
    # Salvar no cache para simular o status
    run_id = f"ollama_{uuid.uuid4()}"
    OLLAMA_RUNS_CACHE[run_id] = {
        "node_id": node_id,
        "output": generated_text
    }
    
    return {"run_id": run_id}

async def publish_workflow_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/workflow/{workflow_id}/publish"
    return await proxy_request_helper("POST", url, payload)

async def template_workflow_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/workflow/{workflow_id}/template"
    return await proxy_request_helper("POST", url, payload)

async def cloudfront_signed_url_helper(payload: dict):
    url = "https://api.muapi.ai/workflow/cloudfront-signed-url"
    return await proxy_request_helper("POST", url, payload)

async def generate_thumbnail_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/thumbnail"
    return await proxy_request_helper("POST", url, payload)

async def get_file_upload_url_helper(params: dict):
    import urllib.parse
    query_string = urllib.parse.urlencode(params)
    url = f"https://api.muapi.ai/app/get_file_upload_url?{query_string}"
    return await proxy_request_helper("GET", url)

async def get_workflow_last_run(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/get-workflow-last-run/{workflow_id}"
    return await proxy_request_helper("GET", url)

async def architect_workflow_helper(payload: dict):
    url = "https://api.muapi.ai/workflow/architect"
    return await proxy_request_helper("POST", url, payload)

async def poll_architect_result_helper(id: str):
    url = f"https://api.muapi.ai/workflow/poll-architect/{id}/result"
    return await proxy_request_helper("GET", url)

async def delete_node_run_by_id_helper(node_run_id: str):
    url = f"https://api.muapi.ai/workflow/node-run/{node_run_id}"
    return await proxy_request_helper("DELETE", url)

async def update_workflow_category_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/update-category/{workflow_id}"
    return await proxy_request_helper("POST", url, payload)

async def get_workflow_api_inputs_helper(workflow_id: str):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/api-inputs"
    return await proxy_request_helper("GET", url)

async def execute_workflow_via_api_helper(workflow_id: str, payload: dict):
    url = f"https://api.muapi.ai/workflow/{workflow_id}/api-execute"
    return await proxy_request_helper("POST", url, payload)

async def get_workflow_api_outputs_helper(run_id: str):
    url = f"https://api.muapi.ai/workflow/run/{run_id}/api-outputs"
    return await proxy_request_helper("GET", url)

async def proxy_upload_helper(file_name: str, file_content: bytes, content_type: str):
    upload_info = await get_file_upload_url_helper({"filename": file_name})
    url = upload_info.get("url")
    fields = upload_info.get("fields")
    
    if not url or not fields:
        raise HTTPException(status_code=500, detail="Failed to retrieve upload parameters from MuAPI")
    
    # Preparar dados para o S3
    data = fields
    files = {"file": (file_name, file_content, content_type)}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, data=data, files=files, timeout=120.0)
        except httpx.RequestError as e:
            logger.error(f"S3 Upload Request Error: {e}")
            raise HTTPException(status_code=500, detail=f"Error connecting to S3 storage: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error uploading to S3: {e}")
            raise HTTPException(status_code=500, detail=f"Internal Server Error during S3 upload: {str(e)}")
            
    if response.status_code in [200, 204]:
        uploaded_url = f"https://cdn.muapi.ai/{fields['key']}"
        return {"uploadedUrl": uploaded_url}
    else:
        logger.warning(f"S3 returned status code {response.status_code}: {response.text}")
        raise HTTPException(status_code=response.status_code, detail=f"Failed to upload to S3: {response.text}")

async def calculate_dynamic_cost_helper(payload: dict):
    url = "https://api.muapi.ai/app/calculate_dynamic_cost"
    return await proxy_request_helper("POST", url, payload)


