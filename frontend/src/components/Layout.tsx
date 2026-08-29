import type { ReactNode } from "react";
import { Link, NavLink } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <div>
            <p className="eyebrow">Stock Intelligence</p>
            <Link to="/" className="brand-link">
              <h1>Market Intelligence</h1>
            </Link>
          </div>
          <nav className="main-nav">
            <NavLink to="/" end>
              Dashboard
            </NavLink>
            <NavLink to="/anomalies">Alerts</NavLink>
            <NavLink to="/watchlist">Watchlist</NavLink>
            <NavLink to="/posts">Posts</NavLink>
            <NavLink to="/sources">Sources</NavLink>
            <NavLink to="/settings">Settings</NavLink>
            {user ? (
              <button type="button" className="nav-button" onClick={logout}>
                Sign out
              </button>
            ) : null}
          </nav>
        </div>
      </header>
      <main className="app-main">{children}</main>
    </div>
  );
}
