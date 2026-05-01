import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { Chat, Document, Message, Citation } from '../types';

interface AppState {
  // UI State
  sidebarOpen: boolean;
  currentChatId: string | null;
  theme: 'light' | 'dark';

  // Data
  chats: Chat[];
  documents: Document[];
  currentMessages: Message[];
  selectedDocuments: string[];

  // Loading States
  isLoadingChats: boolean;
  isLoadingDocuments: boolean;
  isSendingMessage: boolean;
  isUploading: boolean;

  // Actions
  setSidebarOpen: (open: boolean) => void;
  setCurrentChatId: (chatId: string | null) => void;
  setTheme: (theme: 'light' | 'dark') => void;

  setChats: (chats: Chat[]) => void;
  addChat: (chat: Chat) => void;
  updateChat: (chat: Chat) => void;
  removeChat: (chatId: string) => void;

  setDocuments: (documents: Document[]) => void;
  addDocument: (document: Document) => void;
  updateDocument: (document: Document) => void;
  removeDocument: (documentId: string) => void;

  setCurrentMessages: (messages: Message[]) => void;
  addMessage: (message: Message) => void;
  updateLastMessage: (content: string) => void;
  updateLastMessageCitations: (citations: Citation[]) => void;

  setSelectedDocuments: (documentIds: string[]) => void;
  toggleDocumentSelection: (documentId: string) => void;

  setIsLoadingChats: (loading: boolean) => void;
  setIsLoadingDocuments: (loading: boolean) => void;
  setIsSendingMessage: (loading: boolean) => void;
  setIsUploading: (loading: boolean) => void;
}

export const useStore = create<AppState>()(
  persist(
    (set) => ({
      // UI State
      sidebarOpen: true,
      currentChatId: null,
      theme: 'light',

      // Data
      chats: [],
      documents: [],
      currentMessages: [],
      selectedDocuments: [],

      // Loading States
      isLoadingChats: false,
      isLoadingDocuments: false,
      isSendingMessage: false,
      isUploading: false,

      // Actions
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setCurrentChatId: (chatId) => set({ currentChatId: chatId }),
      setTheme: (theme) => set({ theme }),

      setChats: (chats) => set({ chats }),
      addChat: (chat) => set((state) => ({ chats: [chat, ...state.chats] })),
      updateChat: (chat) =>
        set((state) => ({
          chats: state.chats.map((c) => (c.id === chat.id ? chat : c)),
        })),
      removeChat: (chatId) =>
        set((state) => ({
          chats: state.chats.filter((c) => c.id !== chatId),
          currentChatId: state.currentChatId === chatId ? null : state.currentChatId,
        })),

      setDocuments: (documents) => set({ documents }),
      addDocument: (document) =>
        set((state) => ({ documents: [document, ...state.documents] })),
      updateDocument: (document) =>
        set((state) => ({
          documents: state.documents.map((d) =>
            d.id === document.id ? document : d
          ),
        })),
      removeDocument: (documentId) =>
        set((state) => ({
          documents: state.documents.filter((d) => d.id !== documentId),
          selectedDocuments: state.selectedDocuments.filter(
            (id) => id !== documentId
          ),
        })),

      setCurrentMessages: (messages) => set({ currentMessages: messages }),
      addMessage: (message) =>
        set((state) => ({
          currentMessages: [...state.currentMessages, message],
        })),
      updateLastMessage: (content) =>
        set((state) => {
          const messages = state.currentMessages;
          if (messages.length === 0) return state;
          const lastIndex = messages.length - 1;
          const lastMessage = messages[lastIndex];
          if (lastMessage && lastMessage.role === 'assistant') {
            const updatedMessages = messages.map((msg, idx) =>
              idx === lastIndex
                ? { ...msg, content: msg.content + content }
                : msg
            );
            return { currentMessages: updatedMessages };
          }
          return state;
        }),
      updateLastMessageCitations: (citations) =>
        set((state) => {
          const messages = state.currentMessages;
          if (messages.length === 0) return state;
          const lastIndex = messages.length - 1;
          const lastMessage = messages[lastIndex];
          if (lastMessage && lastMessage.role === 'assistant') {
            const updatedMessages = messages.map((msg, idx) =>
              idx === lastIndex
                ? { ...msg, citations: citations }
                : msg
            );
            return { currentMessages: updatedMessages };
          }
          return state;
        }),

      setSelectedDocuments: (documentIds) =>
        set({ selectedDocuments: documentIds }),
      toggleDocumentSelection: (documentId) =>
        set((state) => ({
          selectedDocuments: state.selectedDocuments.includes(documentId)
            ? state.selectedDocuments.filter((id) => id !== documentId)
            : [...state.selectedDocuments, documentId],
        })),

      setIsLoadingChats: (loading) => set({ isLoadingChats: loading }),
      setIsLoadingDocuments: (loading) => set({ isLoadingDocuments: loading }),
      setIsSendingMessage: (loading) => set({ isSendingMessage: loading }),
      setIsUploading: (loading) => set({ isUploading: loading }),
    }),
    {
      name: 'intellidb-storage',
      partialize: (state) => ({
        theme: state.theme,
        sidebarOpen: state.sidebarOpen,
      }),
    }
  )
);

export default useStore;
