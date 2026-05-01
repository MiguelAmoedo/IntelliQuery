import axios, { AxiosInstance } from 'axios';
import {
  Document,
  DocumentUploadResponse,
  DocumentListResponse,
  Chat,
  ChatListResponse,
  Message,
  QueryRequest,
  QueryResponse,
} from '../types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

class ApiService {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 60000,
    });

    // Interceptors
    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        console.error('API Error:', error);
        return Promise.reject(error);
      }
    );
  }

  // Documents
  async uploadDocument(file: File): Promise<DocumentUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await this.client.post('/documents', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async getDocuments(limit: number = 100, offset: number = 0): Promise<DocumentListResponse> {
    const response = await this.client.get('/documents', {
      params: { limit, offset },
    });
    return response.data;
  }

  async getDocument(id: string): Promise<Document> {
    const response = await this.client.get(`/documents/${id}`);
    return response.data;
  }

  async deleteDocument(id: string): Promise<void> {
    await this.client.delete(`/documents/${id}`);
  }

  // Chats
  async createChat(title?: string): Promise<Chat> {
    const response = await this.client.post('/chats', { title });
    return response.data;
  }

  async getChats(limit: number = 100, offset: number = 0): Promise<ChatListResponse> {
    const response = await this.client.get('/chats', {
      params: { limit, offset },
    });
    return response.data;
  }

  async getChat(id: string): Promise<Chat> {
    const response = await this.client.get(`/chats/${id}`);
    return response.data;
  }

  async getChatMessages(chatId: string, limit: number = 100): Promise<Message[]> {
    const response = await this.client.get(`/chats/${chatId}/messages`, {
      params: { limit },
    });
    return response.data;
  }

  async addDocumentToChat(chatId: string, documentId: string): Promise<void> {
    await this.client.post(`/chats/${chatId}/documents/${documentId}`);
  }

  // Query
  async query(request: QueryRequest): Promise<QueryResponse> {
    const response = await this.client.post('/chats/query', request);
    return response.data;
  }

  async queryStream(
    request: QueryRequest,
    onChunk: (chunk: { type: string; content?: string; citation?: any; error?: string }) => void,
    onDone: () => void,
    onError: (error: string) => void
  ): Promise<void> {
    const response = await fetch(`${API_BASE_URL}/chats/query/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.body) {
      onError('No response body');
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();

    try {
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              onChunk(data);

              if (data.type === 'done') {
                onDone();
                return;
              }
              if (data.type === 'error') {
                onError(data.error || 'Unknown error');
                return;
              }
            } catch (e) {
              console.error('Error parsing chunk:', e);
            }
          }
        }
      }
      onDone();
    } catch (error) {
      onError(error instanceof Error ? error.message : 'Stream error');
    } finally {
      reader.releaseLock();
    }
  }
}

export const apiService = new ApiService();
export default apiService;
