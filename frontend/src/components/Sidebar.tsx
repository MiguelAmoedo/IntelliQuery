import {
  Box,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  ListItemAvatar,
  Avatar,
  Typography,
  Button,
  Divider,
  IconButton,
  Tooltip,
  Chip,
  LinearProgress,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DeleteIcon from '@mui/icons-material/Delete';
import ChatIcon from '@mui/icons-material/Chat';
import DescriptionIcon from '@mui/icons-material/Description';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import { useStore } from '../store/useStore';
import { useState, useRef } from 'react';
import { apiService } from '../services/api';
import { formatDistanceToNow } from 'date-fns';
import { ptBR } from 'date-fns/locale';

const DRAWER_WIDTH = 300;

function Sidebar() {
  const {
    sidebarOpen,
    chats,
    documents,
    currentChatId,
    setCurrentChatId,
    setChats,
    addChat,
    addDocument,
    updateDocument,
    removeDocument,
    isLoadingChats,
    isLoadingDocuments,
    isUploading,
    setIsUploading,
  } = useStore();

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleNewChat = async () => {
    try {
      const chat = await apiService.createChat('Nova Conversa');
      addChat(chat);
      setCurrentChatId(chat.id);
    } catch (error) {
      console.error('Error creating chat:', error);
    }
  };

  const handleChatSelect = (chatId: string) => {
    setCurrentChatId(chatId);
  };

  const handleDeleteChat = async (chatId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      // TODO: Implement delete chat API
      // await apiService.deleteChat(chatId);
      // For now, just filter it out
      const filtered = chats.filter((c) => c.id !== chatId);
      setChats(filtered);
      if (currentChatId === chatId) {
        setCurrentChatId(null);
      }
    } catch (error) {
      console.error('Error deleting chat:', error);
    }
  };

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const handleFileSelect = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    try {
      const response = await apiService.uploadDocument(file);

      // Add to documents list with pending status
      const newDoc = {
        id: response.document_id,
        filename: file.name,
        original_name: file.name,
        file_size: file.size,
        mime_type: file.type,
        document_type: file.name.split('.').pop() || 'unknown',
        status: 'pending' as const,
        metadata: {},
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      };
      addDocument(newDoc);

      // TODO: Subscribe to WebSocket updates for document processing
    } catch (error) {
      console.error('Error uploading document:', error);
    } finally {
      setIsUploading(false);
      // Reset input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'processing':
        return 'warning';
      case 'failed':
        return 'error';
      default:
        return 'default';
    }
  };

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'completed':
        return 'Pronto';
      case 'processing':
        return 'Processando';
      case 'pending':
        return 'Pendente';
      case 'failed':
        return 'Erro';
      default:
        return status;
    }
  };

  return (
    <Drawer
      variant="persistent"
      anchor="left"
      open={sidebarOpen}
      sx={{
        width: DRAWER_WIDTH,
        flexShrink: 0,
        '& .MuiDrawer-paper': {
          width: DRAWER_WIDTH,
          boxSizing: 'border-box',
          position: 'relative',
        },
      }}
    >
      <Box sx={{ overflow: 'auto', height: '100%', display: 'flex', flexDirection: 'column' }}>
        {/* Chats Section */}
        <Box sx={{ p: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography variant="h6">Conversas</Typography>
            <Button
              variant="contained"
              size="small"
              startIcon={<AddIcon />}
              onClick={handleNewChat}
            >
              Nova
            </Button>
          </Box>

          {isLoadingChats ? (
            <LinearProgress />
          ) : (
            <List dense>
              {chats.map((chat) => (
                <ListItem
                  key={chat.id}
                  disablePadding
                  secondaryAction={
                    <IconButton
                      edge="end"
                      size="small"
                      onClick={(e) => handleDeleteChat(chat.id, e)}
                    >
                      <DeleteIcon fontSize="small" />
                    </IconButton>
                  }
                >
                  <ListItemButton
                    selected={currentChatId === chat.id}
                    onClick={() => handleChatSelect(chat.id)}
                  >
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: currentChatId === chat.id ? 'primary.main' : 'grey.400' }}>
                        <ChatIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={chat.title}
                      secondary={formatDistanceToNow(new Date(chat.updated_at), {
                        addSuffix: true,
                        locale: ptBR,
                      })}
                      primaryTypographyProps={{
                        noWrap: true,
                        fontWeight: currentChatId === chat.id ? 'bold' : 'normal',
                      }}
                    />
                  </ListItemButton>
                </ListItem>
              ))}

              {chats.length === 0 && (
                <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
                  Nenhuma conversa ainda
                </Typography>
              )}
            </List>
          )}
        </Box>

        <Divider />

        {/* Documents Section */}
        <Box sx={{ p: 2, flex: 1 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography variant="h6">Documentos</Typography>
            <Tooltip title="Upload de documento">
              <IconButton color="primary" onClick={handleUploadClick} disabled={isUploading}>
                <CloudUploadIcon />
              </IconButton>
            </Tooltip>
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileSelect}
              style={{ display: 'none' }}
              accept=".pdf,.docx,.xlsx,.xls,.csv"
            />
          </Box>

          {isUploading && <LinearProgress sx={{ mb: 2 }} />}

          {isLoadingDocuments ? (
            <LinearProgress />
          ) : (
            <List dense>
              {documents.map((doc) => (
                <ListItem key={doc.id} disablePadding>
                  <ListItemButton>
                    <ListItemAvatar>
                      <Avatar sx={{ bgcolor: 'grey.300' }}>
                        <DescriptionIcon />
                      </Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={doc.original_name}
                      secondary={
                        <Chip
                          size="small"
                          label={getStatusLabel(doc.status)}
                          color={getStatusColor(doc.status) as any}
                          sx={{ mt: 0.5 }}
                        />
                      }
                      primaryTypographyProps={{
                        noWrap: true,
                        variant: 'body2',
                      }}
                    />
                  </ListItemButton>
                </ListItem>
              ))}

              {documents.length === 0 && (
                <Typography variant="body2" color="text.secondary" sx={{ textAlign: 'center', py: 2 }}>
                  Nenhum documento ainda
                </Typography>
              )}
            </List>
          )}
        </Box>
      </Box>
    </Drawer>
  );
}

export default Sidebar;
