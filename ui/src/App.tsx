import { Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { OverviewPage } from './pages/OverviewPage';
import { ApiReferencePage } from './pages/ApiReferencePage';
import { KnowledgeLayout, GlossaryPage, AboutPage, ToolsPage, CodePage } from './pages/knowledge/KnowledgePages';
import { LearnPage } from './pages/LearnPage';

/** Route table. Each left-menu item maps to one page. */
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<OverviewPage />} />
        <Route path="api" element={<ApiReferencePage />} />
        <Route path="knowledge" element={<KnowledgeLayout />}>
          <Route index element={<Navigate to="glossary" replace />} />
          <Route path="glossary" element={<GlossaryPage />} />
          <Route path="about" element={<AboutPage />} />
          <Route path="tools" element={<ToolsPage />} />
          <Route path="code" element={<CodePage />} />
        </Route>
        <Route path="learn" element={<LearnPage />} />
        <Route path="*" element={<section className="card"><h1>Page not found</h1><p className="muted">Use the left menu.</p></section>} />
      </Route>
    </Routes>
  );
}
