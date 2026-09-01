# backlogs.md — Funcionalidades e Status

Acompanhamento do desenvolvimento do ecossistema do **Vibe Workflow**.

## 🚀 Funcionalidades Concluídas

| Funcionalidade | Descrição | Prioridade | Status |
| :--- | :--- | :--- | :--- |
| **Inicialização Local** | Configuração do ambiente FastAPI (venv) e do monorepo Next.js. | Alta | **Concluído** |
| **Integração de Credenciais** | Criptografia ambiental usando arquivos `.env` com suporte para chaves de API da MuAPI. | Alta | **Concluído** |
| **Proxy de Upload Local (CORS Fix)** | Rota local `/api/app/proxy_upload` para resolver problemas de política de CORS do S3 AWS no navegador. | Alta | **Concluído** |
| **Robustez no Cálculo de Custo** | Tratamento seguro de conexões com `console.warn` em `useGenerationCost` para evitar travamentos pelo overlay de erro do Next.js. | Alta | **Concluído** |
| **Resolução Global de CORS CDN** | Filtro inteligente de requisições `HEAD` no `ImageNode` e `UploadNode` para remover erros de CORS de assets em CDNs externas. | Média | **Concluído** |
| **Centralização Documental** | Criação da pasta `/docs` contendo `CONTEXT.md`, `SYSTEM-API.md` e `backlogs.md`. | Média | **Concluído** |
| **Suporte ao Ollama Local** | Integração offline e gratuita com suporte local para os modelos Gemma 4 31B e Ministral 3 14B com suporte completo a multimodalidade (visão), uploads diretos e digitação livre no painel de propriedades. | Alta | **Concluído** |
| **Tratamento Resiliente de Saídas e Erros** | Validação de tipagem e tratamento de objetos de erro em `ImageNode` e `UploadNode`, evitando erros de runtime (`startsWith is not a function`) no Next.js quando a API retorna erros de rate limit ou respostas não-string. | Alta | **Concluído** |


---

## 📅 Backlog de Desenvolvimento (Futuro)

| Funcionalidade | Descrição | Prioridade | Status |
| :--- | :--- | :--- | :--- |
| **Suporte Offline** | Possibilidade de carregar nós pré-definidos caso a API principal fique indisponível. | Média | Planejado |
| **Histórico de Workflows** | Armazenamento local leve (como SQLite) dos fluxos já desenhados pelo usuário. | Baixa | Planejado |
