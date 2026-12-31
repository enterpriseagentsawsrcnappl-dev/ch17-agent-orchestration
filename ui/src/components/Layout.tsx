import { NavLink, Outlet } from 'react-router-dom';

export interface NavItem {
  to: string;
  label: string;
  end?: boolean;
}

export interface NavGroup {
  id: string;
  label: string;
  items: NavItem[];
}

/** Left menu, in the order users see it. Check My Understanding sits at the bottom. */
export const NAV_TOP: NavItem[] = [
  { to: '/', label: 'Overview', end: true },
  { to: '/api', label: 'API reference' },
];

export const NAV_KB: NavGroup = {
  id: 'kb',
  label: 'Knowledge Base',
  items: [
    { to: '/knowledge/glossary', label: 'Term glossary' },
    { to: '/knowledge/about', label: 'About this Project' },
    { to: '/knowledge/tools', label: 'Tools & Frameworks' },
    { to: '/knowledge/code', label: 'Code explainer' },
  ],
};

export const NAV_BOTTOM: NavItem = { to: '/learn', label: 'Check My Understanding' };

function link(item: NavItem) {
  return (
    <NavLink key={item.to} to={item.to} end={item.end}
      className={({ isActive }) => `nav-link ${isActive ? 'nav-link-active' : ''}`}>
      <span className="nav-dot" aria-hidden="true" />
      <span>{item.label}</span>
    </NavLink>
  );
}

export function Layout() {
  return (
    <div className="shell">
      <aside className="sidebar" aria-label="Primary">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">RO</span>
          <div>
            <strong>Research Orchestration</strong>
            <span className="brand-sub">ch17 · LangGraph and Strands</span>
          </div>
        </div>
        <nav aria-label="Main navigation" className="nav">
          <div className="nav-group">
            <ul>{NAV_TOP.map((i) => <li key={i.to}>{link(i)}</li>)}</ul>
          </div>
          <div className="nav-group">
            <p className="nav-label" id="nav-kb">{NAV_KB.label}</p>
            <ul aria-labelledby="nav-kb">{NAV_KB.items.map((i) => <li key={i.to}>{link(i)}</li>)}</ul>
          </div>
        </nav>
        <div className="nav-footer">
          <hr className="nav-divider" />
          {link(NAV_BOTTOM)}
        </div>
      </aside>
      <div className="main-col">
        <header className="topbar">
          <span className="chip"><span className="chip-label">API</span> port 19017</span>
          <span className="chip chip-muted">Synthetic demo data only</span>
        </header>
        <main id="main" className="content" tabIndex={-1}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
