import { useEffect } from 'react';
import { Box } from '@mui/material';
import { useStore } from './store/useStore';
import Layout from './components/Layout';
import ChatArea from './components/ChatArea';
import Sidebar from './components/Sidebar';
import { apiService } from './services/api';
import { v4 as uuidv4 } from 'uuid';

function App() {
  const {
    setChats,
    setDocuments,
    setIsLoadingChats,
    setIsLoadingDocuments,
  } = useStore();

  useEffect(() => {
    // Generate client ID if not exists
    const clientId = localStorage.getItem('clientId') || uuidv4();
    localStorage.setItem('clientId', clientId);

    // Load initial data
    loadChats();
    loadDocuments();
  }, []);

  const loadChats = async () => {
    setIsLoadingChats(true);
    try {
      const response = await apiService.getChats();
      setChats(response.chats);
    } catch (error) {
      console.error('Error loading chats:', error);
    } finally {
      setIsLoadingChats(false);
    }
  };

  const loadDocuments = async () => {
    setIsLoadingDocuments(true);
    try {
      const response = await apiService.getDocuments();
      setDocuments(response.documents);
    } catch (error) {
      console.error('Error loading documents:', error);
    } finally {
      setIsLoadingDocuments(false);
    }
  };

  return (
    <Box sx={{ display: 'flex', height: '100vh' }}>
      <Layout>
        <Sidebar />
        <ChatArea />
      </Layout>
    </Box>
  );
}

export default App;
