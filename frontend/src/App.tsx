import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Layout } from './components/Layout'
import { HomePage } from './pages/HomePage'
import { ProgressPage } from './pages/ProgressPage'
import { AuditPage } from './pages/AuditPage'
import { IssuesPage } from './pages/IssuesPage'
import { HistoryPage } from './pages/HistoryPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Layout><HomePage /></Layout>} />
          <Route path="/audit/:id/progress" element={<Layout><ProgressPage /></Layout>} />
          <Route path="/audit/:id" element={<Layout><AuditPage /></Layout>} />
          <Route path="/audit/:id/issues" element={<Layout><IssuesPage /></Layout>} />
          <Route path="/history" element={<Layout><HistoryPage /></Layout>} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
