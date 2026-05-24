# CONTEXT.md — Arquitetura e Especificações Técnicas

Este documento descreve a infraestrutura técnica e escolhas de design arquitetural para o **Vibe Workflow**.

## 🏗️ Visão Geral da Arquitetura

O projeto é estruturado como um monorepo modular e flexível:

```text
Vibe-Workflow/
├── docs/                # Documentação técnica do sistema
├── client/              # Frontend principal desenvolvido em Next.js
├── packages/
│   └── workflow-builder/ # Biblioteca compartilhada (Editor Visual baseado em React Flow)
└── server/              # Backend FastAPI em Python
```

### 1. Frontend (`client/`)
* **Framework**: Next.js 16.1.1 (usando roteador `app/` e o compilador Turbopack em desenvolvimento).
* **Styling**: Vanilla CSS integrado a TailwindCSS v4.
* **Componentização**: Consome o editor de nós visual através do workspace local do npm (`packages/workflow-builder`).

### 2. Biblioteca do Editor de Nós (`packages/workflow-builder/`)
* **Biblioteca Principal**: `reactflow` (gerenciamento de nós, conexões e renderização do canvas).
* **Compilação**: Compilado via **Babel** e Tailwind v3 de forma independente para a pasta `dist/` para empacotamento ágil.
* **Componentes Customizados**:
  * `UploadNode`: Campo de nó que manipula prompts textuais e uploads de mídias (imagens, áudio, vídeos).
  * `ApiNode`: Renderização de nós dinâmicos da API de inteligência artificial.

### 3. Backend (`server/`)
* **Framework**: FastAPI (Python 3.10+).
* **Servidor**: Uvicorn (rodando na porta **8001** para evitar quaisquer conflitos com processos órfãos ou subsistemas do WSL/Docker na porta 8000).
* **Design Pattern**: **Secure Reverse Proxy**.
  * Para evitar vazamento de credenciais no cliente, o backend local intercepta todas as requisições de workflows, injeta a chave de API segura (`MU_API_KEY`) e as repassa de forma transparente para a nuvem da MuAPI (`api.muapi.ai`).
  * **Proxy de Upload Local**: Contorna de maneira robusta as regras de **CORS** do bucket S3 da MuAPI para uploads realizados a partir de `localhost:3000`.
  * **Interceptador de LLM Local (Ollama)**: Identifica chamadas de execução para modelos Ollama locais (`ministral-3:14b-cloud` e `gemma4:31b-cloud`) e desvia a requisição do gateway remoto da MuAPI para processar localmente em `http://127.0.0.1:11434`.

---

## 🔒 Considerações de Segurança e CORS

O upload de arquivos no S3 da MuAPI a partir de ambientes locais (`http://localhost:3000`) gerava bloqueios de segurança por parte do navegador (CORS). A criação da rota `/api/app/proxy_upload` moveu essa responsabilidade para a comunicação servidor-para-servidor (FastAPI local -> MuAPI S3), eliminando de forma transparente os erros CORS para desenvolvedores locais ou instâncias auto-hospedadas.

---

## 🦙 Integração de LLM Local (Ollama)

O **Vibe Workflow** permite a execução de modelos de linguagem de larga escala de forma gratuita, local e offline, com suporte completo a prompts textuais e análise multimodal de imagens.

### Mapeamento Inteligente de Modelos e Multimodalidade (Vision)
Os modelos locais são injetados de forma a expor habilidades de visão e texto no canvas, sendo que a seleção de qual modelo do Ollama executar na máquina local do usuário ocorre de forma **dinâmica e inteligente**:
* **Busca Dinâmica via API `/api/tags`**: O backend FastAPI local se conecta ao Ollama da máquina do usuário, extrai a lista de modelos realmente instalados e realiza uma busca de correspondência de melhor esforço:
  1. **Correspondência Exata**: Tenta executar o modelo usando a mesma tag da nuvem (Ex: `gemma4:31b-cloud` ou `ministral-3:14b-cloud`).
  2. **Correspondência sem Sufixo**: Tenta encontrar o modelo sem a tag cloud (Ex: `gemma4:31b` ou `ministral-3:14b`).
  3. **Correspondência de Prefixo/Alias**: Caso tenha outras tags ou tags customizadas instaladas (Ex: `gemma4:...`), o backend detecta automaticamente por similaridade e executa de forma transparente, eliminando a necessidade de o usuário ter que renomear ou baixar novamente arquivos redundantes.
  4. **Feedback Amigável**: Caso o modelo não seja encontrado de nenhuma forma, o backend envia uma mensagem de erro listando explicitamente quais modelos estão instalados no Ollama local para fácil diagnóstico.

### Mecanismo de Execução e Polling
1. **Injeção de Schemas**: A rota `/node-schemas` é interceptada no backend local para injetar dinamicamente as propriedades `prompt`, `system_prompt` e `images_list` (propriedade multimodal do tipo array com suporte a uploads de imagens e previews visuais) com custo `$0.00 (Free)`.
2. **Painel de Propriedades Destravado e Interativo**: Os inputs do painel de propriedades do frontend (`RenderField.jsx`) foram destravados (remoção de `readOnly` e ativação de `onChange` de strings e arquivos) permitindo digitação livre de prompts e uploads de imagens e mídias via proxy local de forma nativa e arrastável.
3. **Conversão Base64 de Imagens**: Se o usuário fornecer imagens na lista `images_list` (seja por upload, handles de conexão ou colando URLs), o backend FastAPI baixa a imagem de forma assíncrona, codifica-a em **base64** e repassa para a chave `"images"` do payload nativo exigido pelo Ollama.
4. **Execução Interceptada**: O backend envia a requisição para a API local em `http://localhost:11434/api/generate` com timeout estendido de 120 segundos.
5. **Simulação de Status por Cache**: Um identificador de execução local (`ollama_...`) é retornado ao cliente. O status de execução é mantido no cache em memória (`OLLAMA_RUNS_CACHE`) para responder instantaneamente aos ciclos de polling do frontend, simulando o status `completed` esperado pelo editor visual.
6. **Tratamento de Erros e Resiliência**: Caso o Ollama local não esteja ativo ou o modelo correspondente não tenha sido baixado via `ollama run <modelo>`, o backend retorna mensagens de erro amigáveis instruindo o usuário sobre como proceder.


