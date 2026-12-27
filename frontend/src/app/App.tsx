import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./Layout";
import { CalendarPage } from "@/features/calendar/CalendarPage";
import { AuthGate } from "@/features/auth/components/AuthGate";
import { ConversationProvider } from "@/features/chat/components/ConversationProvider";
import { ChatPage } from "@/features/chat/ChatPage";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { DocumentDetailPage } from "@/features/documents/DocumentDetailPage";
import { DocumentsPage } from "@/features/documents/DocumentsPage";
import { NotFoundPage } from "./NotFoundPage";
import { PersonLinks } from "@/features/persons/components/PersonLinks";
import { ReviewPage } from "@/features/review/ReviewPage";
import { SearchPage } from "./SearchPage";
import { SettingsPage } from "./SettingsPage";
import { UploadPage } from "@/features/uploads/UploadPage";

function createQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        // Lokales Werkzeug: Daten gelten kurz als frisch, Fehler werden einmal wiederholt
        staleTime: 10_000,
        retry: 1,
        refetchOnWindowFocus: false,
      },
    },
  });
}

export function App() {
  const [queryClient] = useState(createQueryClient);
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthGate>
          <ConversationProvider>
            <Routes>
              <Route element={<Layout />}>
                <Route index element={<DashboardPage persons={<PersonLinks />} />} />
                <Route path="suche" element={<SearchPage />} />
                <Route path="hochladen" element={<UploadPage />} />
                <Route path="dokumente" element={<DocumentsPage />} />
                <Route path="dokumente/:id" element={<DocumentDetailPage />} />
                <Route path="pruefen" element={<ReviewPage />} />
                <Route path="kalender" element={<CalendarPage />} />
                <Route path="chat" element={<ChatPage />} />
                <Route path="einstellungen" element={<SettingsPage />} />
                <Route path="*" element={<NotFoundPage />} />
              </Route>
            </Routes>
          </ConversationProvider>
        </AuthGate>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
