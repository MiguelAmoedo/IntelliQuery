# IntelliQuery - Chat Inteligente com seus Documentos

Uma aplicação full-stack de RAG (Retrieval-Augmented Generation) que permite fazer upload de documentos (PDF, DOCX, Excel) e interagir via chat conversacional usando LLMs locais via Ollama.

## Funcionalidades

- **Upload de Documentos**: Suporte para PDF, DOCX, XLSX, XLS e CSV
- **Chat Conversacional**: Interface estilo ChatGPT para interação com seus documentos
- **Respostas Contextuais**: Respostas baseadas exclusivamente no conteúdo dos documentos
- **Citações**: Visualização das fontes exatas usadas nas respostas
- **LLM Local**: Total privacidade com modelos locais via Ollama
- **WebSocket**: Atualizações em tempo real durante o processamento
- **Arquitetura Limpa**: Clean Architecture + SOLID principles

## Tecnologias

### Backend
- **FastAPI** - Framework web moderno e rápido
- **SQLAlchemy 2.0** - ORM assíncrono
- **PostgreSQL + pgvector** - Banco de dados com extensão vetorial
- **Redis** - Cache e broker de mensagens
- **Celery** - Processamento assíncrono de tarefas
- **Ollama** - Servidor de LLMs locais

### Frontend
- **React 18** - Biblioteca UI
- **Vite** - Build tool rápido
- **Material UI (MUI)** - Componentes de design
- **Zustand** - State management
- **Axios** - Cliente HTTP

## Arquitetura

```
app/
├── domain/               # Entidades e regras de negócio
│   ├── entities/        # Document, Chat, Message
│   └── repositories/    # Interfaces de repositórios
├── application/         # Casos de uso
│   ├── dto/            # Data Transfer Objects
│   └── use_cases/      # Lógica de aplicação
├── infrastructure/      # Implementações técnicas
│   ├── database/       # SQLAlchemy, repositórios
│   ├── llm/           # Cliente Ollama
│   └── cache/         # Redis cache
├── interfaces/          # Controllers e WebSocket
│   ├── api/          # FastAPI routers
│   └── websocket/    # WebSocket handlers
└── workers/            # Tarefas Celery
```

## Como Executar

### Requisitos

- Docker e Docker Compose
- 8GB+ RAM (para rodar os modelos LLM)
- ~10GB espaço em disco (para modelos e containers)

### Iniciar com Docker Compose

```bash
# Clone o repositório
git clone <repo-url>
cd intellidb

# Inicie todos os serviços
docker-compose up -d

# Ou para ver logs em tempo real
docker-compose up
```

Isso iniciará:
- Frontend em http://localhost:3000
- Backend API em http://localhost:8000
- Documentação Swagger em http://localhost:8000/docs
- PostgreSQL na porta 5432
- Redis na porta 6379
- Ollama na porta 11434

### Primeira Execução

Na primeira execução, o Ollama irá automaticamente baixar os modelos necessários:
- `llama3.2` - Modelo principal para geração de texto
- `nomic-embed-text` - Modelo para embeddings vetoriais

Isso pode levar alguns minutos dependendo da sua conexão.

### Desenvolvimento Local

Se preferir executar localmente sem Docker:

#### Backend
```bash
# Crie ambiente virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Instale dependências
pip install -r requirements.txt

# Configure variáveis de ambiente
export DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/intellidb"
export REDIS_URL="redis://localhost:6379/0"
export OLLAMA_BASE_URL="http://localhost:11434"

# Execute
uvicorn app.main:app --reload
```

#### Worker Celery
```bash
celery -A app.workers.celery_app worker --loglevel=info
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Uso

1. Acesse http://localhost:3000
2. Faça upload de documentos clicando no ícone de upload na barra lateral
3. Crie uma nova conversa
4. Selecione os documentos que deseja consultar
5. Faça perguntas sobre o conteúdo dos documentos

## API Endpoints

### Documentos
- `POST /documents` - Upload de arquivo
- `GET /documents` - Lista documentos
- `GET /documents/{id}` - Obtém documento
- `DELETE /documents/{id}` - Remove documento

### Chats
- `POST /chats` - Cria chat
- `GET /chats` - Lista chats
- `GET /chats/{id}` - Obtém chat
- `GET /chats/{id}/messages` - Mensagens do chat
- `POST /chats/{id}/documents/{doc_id}` - Adiciona documento ao chat
- `POST /chats/query` - Query com resposta completa
- `POST /chats/query/stream` - Query com streaming

### WebSocket
- `ws://localhost:8000/ws/{client_id}` - Conexão em tempo real

## Configuração

Variáveis de ambiente:

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `DATABASE_URL` | URL do PostgreSQL | `postgresql+asyncpg://postgres:postgres@postgres:5432/intellidb` |
| `REDIS_URL` | URL do Redis | `redis://redis:6379/0` |
| `OLLAMA_BASE_URL` | URL do Ollama | `http://ollama:11434` |
| `OLLAMA_MODEL` | Modelo LLM | `llama3.2` |
| `OLLAMA_EMBEDDING_MODEL` | Modelo de embeddings | `nomic-embed-text` |
| `MAX_UPLOAD_SIZE` | Tamanho máximo upload | `52428800` (50MB) |
| `CHUNK_SIZE` | Tamanho dos chunks | `1000` |
| `TOP_K_RETRIEVAL` | Número de chunks retornados | `5` |

## Fluxo de Processamento

```
1. Upload do arquivo
   ↓
2. Validação e armazenamento
   ↓
3. Task Celery enfileirada
   ↓
4. Extração de texto (PyMuPDF/python-docx/pandas)
   ↓
5. Chunking inteligente
   ↓
6. Geração de embeddings (Ollama)
   ↓
7. Indexação vetorial (pgvector)
   ↓
8. Notificação via WebSocket
```

## Fluxo de Consulta RAG

```
1. Usuário envia pergunta
   ↓
2. Geração de embedding da query
   ↓
3. Busca vetorial similar (pgvector)
   ↓
4. Montagem do contexto
   ↓
5. Chamada ao LLM (Ollama)
   ↓
6. Streaming da resposta
   ↓
7. Citações das fontes
```

## Segurança

- Validação de tipos de arquivo
- Limite de tamanho de upload
- Sanitização de inputs
- CORS configurado
- Rate limiting (pronto para implementação)

## Troubleshooting

### Ollama não responde
```bash
docker-compose logs ollama
```
Verifique se os modelos foram baixados corretamente.

### Documentos pendentes
Verifique os logs do worker Celery:
```bash
docker-compose logs worker
```

### Erros de conexão com banco
Verifique se o PostgreSQL está saudável:
```bash
docker-compose ps
```

## Desenvolvimento

### Adicionar novo tipo de documento

1. Crie um novo processador em `app/domain/services/document_processor.py`
2. Implemente a interface `IDocumentProcessor`
3. Registre no `DocumentProcessorService`

### Adicionar novo modelo LLM

1. Acesse o container Ollama:
```bash
docker-compose exec ollama ollama pull <model-name>
```
2. Atualize `OLLAMA_MODEL` no `.env`
3. Reinicie o backend

## Licença

MIT License - veja LICENSE para detalhes.

## Contribuindo

Contribuições são bem-vindas! Por favor:
1. Faça um fork do projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## Roadmap

- [ ] Autenticação JWT
- [ ] Análise de dados tabulares (Data Agent)
- [ ] Exportação de conversas
- [ ] Múltiplos idiomas
- [ ] Métricas e analytics
- [ ] Suporte a mais formatos (PPTX, etc)
