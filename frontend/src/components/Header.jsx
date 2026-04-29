import { Link, useLocation } from "react-router-dom";
import { Clapperboard, Library as LibraryIcon, Sparkles } from "lucide-react";

export default function Header() {
  const { pathname } = useLocation();
  const navLink = (to, label, Icon, testId) => {
    const active = pathname === to || (to !== "/" && pathname.startsWith(to));
    return (
      <Link
        to={to}
        data-testid={testId}
        className={`flex items-center gap-2 px-4 py-2 text-sm tracking-wide transition-colors ${
          active
            ? "text-[#F5A524]"
            : "text-zinc-400 hover:text-zinc-100"
        }`}
      >
        <Icon size={16} strokeWidth={1.5} />
        {label}
      </Link>
    );
  };

  return (
    <header
      data-testid="app-header"
      className="sticky top-0 z-30 border-b border-zinc-900 bg-black/70 backdrop-blur-xl"
    >
      <div className="max-w-7xl mx-auto px-6 lg:px-12 h-16 flex items-center justify-between">
        <Link to="/" data-testid="brand-link" className="flex items-center gap-3 group">
          <div className="w-9 h-9 rounded-md bg-gradient-to-br from-[#F5A524] to-[#D97706] flex items-center justify-center shadow-lg shadow-amber-900/30">
            <Clapperboard size={18} strokeWidth={1.8} className="text-black" />
          </div>
          <div className="leading-tight">
            <div className="font-heading text-base font-medium tracking-tight text-zinc-50">
              FILM<span className="text-[#F5A524]">/</span>AGENT
            </div>
            <div className="text-[10px] uppercase tracking-[0.2em] text-zinc-500">
              Story → Storyboard → Video
            </div>
          </div>
        </Link>
        <nav className="flex items-center gap-2">
          {navLink("/", "Studio", Sparkles, "nav-studio")}
          {navLink("/library", "Library", LibraryIcon, "nav-library")}
        </nav>
      </div>
    </header>
  );
}
