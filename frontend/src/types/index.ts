export interface Document {
  id: string;
  filename: string;
  original_name: string;
  file_size: number;
  mime_type: string;
  document_type: string;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  content?: string;
  metadata: Record<string, any>;
  created_at: string;
  updated_at: string;
  processed_at?: string;
  error_message?: string;
}

export interface DocumentUploadResponse {
  document_id: string;
  message: string;
  status: string;
}

export interface DocumentListResponse {
  documents: Document[];
  total: number;
  page: number;
  page_size: number;
}

export interface Chat {
  id: string;
  title: string;
  user_id?: string;
  document_ids: string[];
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface Message {
  id: string;
  chat_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  message_type: 'text' | 'data_analysis' | 'error';
  citations: Citation[];
  metadata: Record<string, any>;
  created_at: string;
}

export interface Citation {
  chunk_id: string;
  document_id: string;
  content_preview: string;
  index: number;
}

export interface ChatListResponse {
  chats: Chat[];
  total: number;
  page: number;
  page_size: number;
}

export interface QueryRequest {
  query: string;
  chat_id?: string;
  document_ids?: string[];
}

export interface QueryResponse {
  answer: string;
  citations: Citation[];
  chat_id: string;
  message_id: string;
}

export interface StreamChunk {
  type: 'text' | 'citation' | 'done' | 'error';
  content?: string;
  citation?: Citation;
  error?: string;
}

export interface DocumentProgress {
  status: string;
  progress: number;
  total_chunks?: number;
  processed?: number;
  total?: number;
  error?: string;
}
