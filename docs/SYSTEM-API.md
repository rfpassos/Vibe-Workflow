# SYSTEM-API.md — Documentação de APIs e Endpoints

Este documento mapeia os endpoints expostos pelo servidor FastAPI local (`http://localhost:8001`) para uso do frontend.

---

## 📂 Roteador de Aplicação (`/api/app`)

### 1. Obter URL de Upload Pré-assinada
* **Endpoint**: `GET /api/app/get_file_upload_url`
* **Descrição**: Solicita à API da MuAPI as chaves e política de upload pré-assinada para o S3 da AWS.
* **Parâmetros de Query**:
  * `filename` (string, obrigatório): Nome do arquivo que será enviado.
* **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "url": "https://muapi.s3.amazonaws.com/",
    "fields": {
      "key": "uploads/...",
      "AWSAccessKeyId": "...",
      "policy": "...",
      "signature": "..."
    }
  }
  ```

### 2. Proxy de Upload Seguro (Correção de CORS)
* **Endpoint**: `POST /api/app/proxy_upload`
* **Descrição**: Endpoint local robusto para receber o arquivo do navegador e realizar o upload de forma direta (servidor para servidor) no S3 da MuAPI. Evita quaisquer erros de CORS (`Access-Control-Allow-Origin`) de ambientes locais (`localhost`).
* **Carga Útil (Multipart/Form-Data)**:
  * `file` (arquivo binário, obrigatório): O arquivo a ser enviado.
* **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "uploadedUrl": "https://cdn.muapi.ai/uploads/seu_arquivo.png"
  }
  ```
### 3. Cálculo de Custo Dinâmico
* **Endpoint**: `POST /api/app/calculate_dynamic_cost`
* **Descrição**: Calcula dinamicamente o custo da geração da inteligência artificial localmente ou chamando a API de faturamento de forma a antever os custos de execução do nó.
* **Carga Útil (JSON)**:
  * `task_name` (string, obrigatório): Identificador do modelo de IA que será executado.
  * `payload` (objeto, obrigatório): Parâmetros e valores inseridos no nó do editor.
* **Resposta de Sucesso (200 OK)**:
  ```json
  {
    "cost": 0.025
  }
  ```
* **Respostas de Erro**:
  * **400 Bad Request**: Se houver campos ausentes na estrutura ou falha de processamento no cálculo.

---

## 🔧 Roteador de Workflows (`/api/workflow`)
Todos os endpoints abaixo atuam como um **proxy transparente** para a API oficial do MuAPI (`https://api.muapi.ai/workflow/*`) usando cabeçalhos seguros contendo a chave `x-api-key`, **exceto** quando os nós selecionam um modelo do Ollama local.

### 1. Criar ou Atualizar um Workflow
* **Endpoint**: `POST /api/workflow/create`
* **Carga Útil**: Configurações em JSON do fluxo.

### 2. Rodar um Workflow
* **Endpoint**: `POST /api/workflow/{workflow_id}/run`

### 3. Executar Geração em um Nó de Texto
* **Endpoint**: `POST /api/workflow/{workflow_id}/node/{node_id}/run`
* **Comportamento Ollama**: Se o campo `model` contido no payload for `ministral-3:14b-cloud` ou `gemma4:31b-cloud`, o servidor intercepta a chamada.
  * O payload em `params` pode incluir:
    * `prompt` (string, obrigatório): Texto da instrução para o modelo.
    * `system_prompt` (string, opcional): Instruções de sistema para guiar a resposta.
    * `images_list` (array de strings/URLs, opcional): Uma lista contendo URLs ou URIs base64 das imagens a serem analisadas visualmente pelo modelo multimodal.
  * O backend FastAPI se conecta ao Ollama local (`GET http://localhost:11434/api/tags`) para obter a lista de modelos instalados na máquina do usuário.
  * De forma inteligente, resolve e seleciona a melhor correspondência (seja a tag exata da nuvem, a versão sem a tag de nuvem, ou outra tag instalada que compartilhe do mesmo prefixo/alias do modelo).
  * Resolve cada imagem de `images_list`, baixa o arquivo binário assincronamente, converte-o para base64 e o encaminha para o Ollama local (`http://localhost:11434/api/generate`) de forma síncrona e transparente.
  * Retorna um `run_id` prefixado com `ollama_` (ex: `ollama_b7e9c...`).

### 4. Consultar Status da Execução
* **Endpoint**: `GET /api/workflow/run/{run_id}/status`
* **Comportamento Ollama**: Se o `run_id` iniciar com `ollama_`, o backend recupera a resposta do cache local (`OLLAMA_RUNS_CACHE`) e retorna imediatamente o payload estruturado com o status `completed` e o texto correspondente, sem fazer chamadas externas.
  * **Resposta Exemplo (Ollama)**:
    ```json
    {
      "nodes": {
        "node_id_do_canvas": [
          {
            "status": "completed",
            "node_run_id": "ollama_12345",
            "result": {
              "id": "res_ollama_12345",
              "outputs": [
                {
                  "type": "text",
                  "value": "Conteúdo gerado localmente pelo modelo do Ollama."
                }
              ]
            }
          }
        ]
      }
    }
    ```

*(Consulte `server/app/routers/workflow_router.py` para visualizar a lista completa de rotas expostas de workflows).*

