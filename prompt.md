🚀 PROMPT FINAL — IntelliQuery (Python + React + RAG + LLM Local)
🎯 Objetivo do Projeto

Desenvolver uma aplicação full-stack robusta, escalável e pronta para produção que permita aos usuários:

Fazer upload de documentos (PDF, DOCX, XLSX/XLS)
Interagir via chat conversacional
Obter respostas baseadas exclusivamente no conteúdo dos documentos (RAG)
Visualizar citações exatas das fontes
Realizar análise inteligente de dados tabulares

A aplicação deve utilizar LLMs locais (via Ollama), garantindo:

Privacidade total dos dados
Independência de APIs externas
Baixo custo operacional
🧠 Arquitetura Geral

A aplicação deve seguir:

Clean Architecture
Princípios SOLID
Baixo acoplamento e alta coesão
Separação clara entre camadas
📦 Estrutura do Backend (Python)
app/
 ├── domain/            # Entidades e regras de negócio
 ├── application/       # Casos de uso
 ├── infrastructure/    # Banco, cache, LLM, fila
 ├── interfaces/        # Controllers (FastAPI)
 ├── workers/           # Tasks assíncronas (Celery)
 └── core/              # Configuração, logs e utilitários
🖥️ Frontend
⚛️ Stack
React.js (com Vite)
Material UI (MUI)
Axios
WebSocket nativo
Zustand ou Redux Toolkit
🎨 Funcionalidades
Upload de arquivos com progresso
Chat conversacional estilo ChatGPT
Exibição de fontes/citações
Atualização em tempo real via WebSocket
Histórico de interações
Interface responsiva e moderna
🐍 Backend (Python)
⚙️ Tecnologias
FastAPI (API REST + WebSocket)
Uvicorn/Gunicorn
Pydantic
SQLAlchemy 2.0
PostgreSQL + pgvector
Celery (processamento assíncrono)
Redis (broker + cache)
🔁 Processamento Assíncrono
Stack
Celery + Redis
Fluxo
Upload do documento
Task enviada ao Celery
Worker processa:
extração de texto
chunking
embeddings
Armazenamento no banco
Atualização de status
Notificação via WebSocket
📄 Processamento de Documentos
Bibliotecas
PyMuPDF (PDF)
python-docx (DOCX)
pandas (XLSX/XLS/CSV)
Pipeline
Extração de conteúdo
Limpeza e normalização
Chunking inteligente
Geração de embeddings
Indexação vetorial
🤖 Integração com LLM (Local)
Servidor
Ollama
Modelos
HTTP via httpx (compatível com OpenAI)
🔍 Sistema RAG
Fluxo
Usuário envia pergunta
Classificador de intenção define:
RAG (documentos)
Data Agent (planilhas)
Geral
Busca vetorial no pgvector
Montagem do contexto
Chamada ao LLM
Resposta com citações
📊 Data Agent (Planilhas)
Funcionalidades
Geração de código Python com LLM
Execução segura com pandas
Análise de dados tabulares
Normalização automática de colunas
Segurança
Execução sandboxed
Timeout configurado
Sem acesso ao sistema operacional
🗄️ Banco de Dados
PostgreSQL + pgvector
Estrutura mínima:
documents
document_chunks
embeddings
chats
messages
⚡ Cache
Redis

Usado para:

Cache de respostas
Cache de embeddings
Sessões temporárias
Performance geral
🔐 Segurança
Validação de arquivos
Limite de tamanho de upload
Sanitização de inputs
CORS configurado
Rate limiting
Autenticação JWT (opcional)
🧩 Docker e Orquestração
Serviços no docker-compose:
frontend (React + Nginx)
backend (FastAPI)
worker (Celery)
redis
postgres (com pgvector)
ollama
📡 Comunicação
REST → operações principais
WebSocket → progresso e respostas em tempo real
⚙️ Boas Práticas (SOLID + Clean Code)
SOLID
SRP: cada módulo com responsabilidade única
OCP: extensível (novos formatos de arquivos)
LSP: contratos bem definidos
ISP: interfaces específicas
DIP: injeção de dependência
Clean Code
Funções pequenas e claras
Nomeação semântica
Separação de camadas
Tratamento consistente de erros
Logs estruturados
📈 Observabilidade
Logging com structlog ou loguru
Health checks (/health)
Monitoramento futuro com Prometheus/Grafana
⚡ Otimizações
Async/await no FastAPI
Pool de conexões no banco
Batch processing de embeddings
Deduplicação de documentos
Lazy loading no frontend
Cache inteligente no Redis
🎯 Resultado Esperado

A aplicação deve ser:

✅ Totalmente funcional
✅ Estável e performática
✅ Escalável
✅ Modular
✅ Segura
✅ Pronta para produção
