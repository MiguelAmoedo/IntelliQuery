import {
  Box,
  Paper,
  Typography,
  TextField,
  IconButton,
  Button,
  Chip,
  Divider,
  Alert,
  CircularProgress,
  Avatar,
} from '@mui/material';
import SendIcon from '@mui/icons-material/Send';
import AttachFileIcon from '@mui/icons-material/AttachFile';
import SmartToyIcon from '@mui/icons-material/SmartToy';
import PersonIcon from '@mui/icons-material/Person';
import { useStore } from '../store/useStore';
import { useState, useEffect, useRef } from 'react';
import { apiService } from '../services/api';
import { createWebSocketService, WebSocketService } from '../services/websocket';
import { Message, Citation } from '../types';
import { v4 as uuidv4 } from 'uuid';

function ChatArea() {
  const {
    currentChatId,
    currentMessages,
    documents,
    selectedDocuments,
    isSendingMessage,
    setCurrentMessages,
    addMessage,
    updateLastMessage,
    setIsSendingMessage,
    toggleDocumentSelection,
  } = useStore();

  const [input, setInput] = useState('');
  const [ws, setWs] = useState<WebSocketService | null>(null);
  const [streamingMessage, setStreamingMessage] = useState('');
  const [citations, setCitations] = useState<Citation[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Initialize WebSocket
  useEffect(() => {
    const clientId = localStorage.getItem('clientId') || uuidv4();
    localStorage.setItem('clientId', clientId);

    const wsService = createWebSocketService(clientId);
    wsService.connect().then(() => {
      setWs(wsService);

      // Handle incoming messages
      wsService.onMessage('chunk', (data) => {
        setStreamingMessage((prev) => prev + (data.content || ''));
      });

      wsService.onMessage('complete', (data) => {
        setStreamingMessage('');
        setIsSendingMessage(false);
      });

      wsService.onMessage('error', (data) => {
        console.error('WebSocket error:', data.error);
        setIsSendingMessage(false);
      });

      wsService.onMessage('document_update', (data) => {
        // Update document status
        console.log('Document update:', data);
      });
    });

    return () => {
      wsService.disconnect();
    };
  }, []);

  // Load messages when chat changes
  useEffect(() => {
    if (currentChatId) {
      loadMessages(currentChatId);
    } else {
      setCurrentMessages([]);
    }
  }, [currentChatId]);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [currentMessages, streamingMessage]);

  const loadMessages = async (chatId: string) => {
    try {
      const messages = await apiService.getChatMessages(chatId);
      setCurrentMessages(messages);
    } catch (error) {
      console.error('Error loading messages:', error);
    }
  };

  const handleSend = async () => {
    if (!input.trim()) return;

    const query = input.trim();
    setInput('');
    setIsSendingMessage(true);
    setStreamingMessage('');
    setCitations([]);

    // Add user message immediately
    const userMessage: Message = {
      id: uuidv4(),
      chat_id: currentChatId || '',
      role: 'user',
      content: query,
      message_type: 'text',
      citations: [],
      metadata: {},
      created_at: new Date().toISOString(),
    };
    addMessage(userMessage);

    // Add empty assistant message for streaming
    const assistantMessage: Message = {
      id: uuidv4(),
      chat_id: currentChatId || '',
      role: 'assistant',
      content: '',
      message_type: 'text',
      citations: [],
      metadata: {},
      created_at: new Date().toISOString(),
    };
    addMessage(assistantMessage);

    // Send via WebSocket if connected
    if (ws) {
      ws.query(query, currentChatId || undefined, selectedDocuments.length > 0 ? selectedDocuments : undefined);
    } else {
      // Fallback to HTTP streaming
      try {
        let fullResponse = '';
        let receivedCitations: Citation[] = [];

        await apiService.queryStream(
          {
            query,
            chat_id: currentChatId || undefined,
            document_ids: selectedDocuments.length > 0 ? selectedDocuments : undefined,
          },
          (chunk) => {
            if (chunk.type === 'text' && chunk.content) {
              fullResponse += chunk.content;
              setStreamingMessage(fullResponse);
              // Update the last message
              updateLastMessage(chunk.content);
            } else if (chunk.type === 'citation' && chunk.citation) {
              receivedCitations.push(chunk.citation);
            }
          },
          () => {
            setStreamingMessage('');
            setCitations(receivedCitations);
            setIsSendingMessage(false);
          },
          (error) => {
            console.error('Stream error:', error);
            setStreamingMessage('');
            setIsSendingMessage(false);
          }
        );
      } catch (error) {
        console.error('Error sending message:', error);
        setIsSendingMessage(false);
      }
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const getAvailableDocuments = () => {
    return documents.filter((d) => d.status === 'completed');
  };

  if (!currentChatId) {
    return (
      <Box
        sx={{
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          p: 4,
          bgcolor: 'background.default',
        }}
      >
        <SmartToyIcon sx={{ fontSize: 80, color: 'primary.main', mb: 2 }} />
        <Typography variant="h4" gutterBottom>
          Bem-vindo ao IntelliQuery
        </Typography>
        <Typography variant="body1" color="text.secondary" textAlign="center" sx={{ maxWidth: 500, mb: 3 }}>
          Faça upload de documentos e faça perguntas sobre eles. 
          Nossa IA analisará o conteúdo e responderá baseada exclusivamente nos seus documentos.
        </Typography>
        <Typography variant="body2" color="text.secondary">
          Crie uma nova conversa pelo menu lateral para começar.
        </Typography>
      </Box>
    );
  }

  return (
    <Box
      sx={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        bgcolor: 'background.default',
      }}
    >
      {/* Document Selection */}
      {getAvailableDocuments().length > 0 && (
        <Paper elevation={0} sx={{ p: 2, borderRadius: 0 }}>
          <Typography variant="subtitle2" gutterBottom>
            Documentos disponíveis para consulta:
          </Typography>
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
            {getAvailableDocuments().map((doc) => (
              <Chip
                key={doc.id}
                label={doc.original_name}
                icon={<AttachFileIcon />}
                onClick={() => toggleDocumentSelection(doc.id)}
                color={selectedDocuments.includes(doc.id) ? 'primary' : 'default'}
                variant={selectedDocuments.includes(doc.id) ? 'filled' : 'outlined'}
                clickable
                size="small"
              />
            ))}
          </Box>
          {selectedDocuments.length > 0 && (
            <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
              {selectedDocuments.length} documento(s) selecionado(s)
            </Typography>
          )}
        </Paper>
      )}

      {/* Messages */}
      <Box
        sx={{
          flex: 1,
          overflow: 'auto',
          p: 2,
          display: 'flex',
          flexDirection: 'column',
          gap: 2,
        }}
      >
        {currentMessages.length === 0 ? (
          <Box
            sx={{
              flex: 1,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Typography variant="body1" color="text.secondary">
              Envie uma mensagem para começar a conversa
            </Typography>
          </Box>
        ) : (
          currentMessages.map((message, index) => (
            <Box
              key={message.id}
              sx={{
                display: 'flex',
                gap: 2,
                alignSelf: message.role === 'user' ? 'flex-end' : 'flex-start',
                maxWidth: '80%',
              }}
            >
              {message.role === 'assistant' && (
                <Avatar sx={{ bgcolor: 'primary.main' }}>
                  <SmartToyIcon />
                </Avatar>
              )}

              <Paper
                elevation={1}
                sx={{
                  p: 2,
                  bgcolor: message.role === 'user' ? 'primary.main' : 'background.paper',
                  color: message.role === 'user' ? 'primary.contrastText' : 'text.primary',
                  borderRadius: 2,
                }}
              >
                <Typography variant="body1" sx={{ whiteSpace: 'pre-wrap' }}>
                  {message.content || (index === currentMessages.length - 1 && isSendingMessage ? streamingMessage : '')}
                </Typography>

                {/* Citations */}
                {message.citations && message.citations.length > 0 && (
                  <Box sx={{ mt: 2 }}>
                    <Divider sx={{ my: 1 }} />
                    <Typography variant="caption" color="text.secondary">
                      Fontes:
                    </Typography>
                    {message.citations.map((citation, idx) => (
                      <Paper
                        key={idx}
                        variant="outlined"
                        sx={{
                          p: 1,
                          mt: 0.5,
                          fontSize: '0.75rem',
                          bgcolor: 'action.hover',
                        }}
                      >
                        <Typography variant="caption" display="block" color="text.secondary">
                          [{citation.index}] {citation.content_preview}
                        </Typography>
                      </Paper>
                    ))}
                  </Box>
                )}
              </Paper>

              {message.role === 'user' && (
                <Avatar sx={{ bgcolor: 'secondary.main' }}>
                  <PersonIcon />
                </Avatar>
              )}
            </Box>
          ))
        )}

        {/* Streaming indicator */}
        {isSendingMessage && streamingMessage === '' && (
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
            <Avatar sx={{ bgcolor: 'primary.main' }}>
              <SmartToyIcon />
            </Avatar>
            <Paper elevation={1} sx={{ p: 2, display: 'flex', gap: 0.5 }}>
              <span className="typing-dot">●</span>
              <span className="typing-dot">●</span>
              <span className="typing-dot">●</span>
            </Paper>
          </Box>
        )}

        <div ref={messagesEndRef} />
      </Box>

      {/* Input */}
      <Paper elevation={2} sx={{ p: 2, borderRadius: 0 }}>
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-end' }}>
          <TextField
            fullWidth
            multiline
            maxRows={4}
            placeholder="Digite sua pergunta..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={isSendingMessage}
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 3,
              },
            }}
          />
          <IconButton
            color="primary"
            onClick={handleSend}
            disabled={!input.trim() || isSendingMessage}
            sx={{
              bgcolor: 'primary.main',
              color: 'primary.contrastText',
              '&:hover': {
                bgcolor: 'primary.dark',
              },
              '&.Mui-disabled': {
                bgcolor: 'action.disabledBackground',
                color: 'action.disabled',
              },
            }}
          >
            {isSendingMessage ? <CircularProgress size={24} color="inherit" /> : <SendIcon />}
          </IconButton>
        </Box>
      </Paper>
    </Box>
  );
}

export default ChatArea;
