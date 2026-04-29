import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { Film, MessageSquare, Sparkles } from "lucide-react";

const ICONS = {
  linear: Film,
  ambiguous: Sparkles,
  "dialogue-heavy": MessageSquare,
};

export default function SeedCards({ onSelect }) {
  const [seeds, setSeeds] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get("/seeds")
      .then(({ data }) => setSeeds(data))
      .catch(() => setSeeds([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="text-xs text-zinc-500 font-mono-tech" data-testid="seeds-loading">
        Loading story seeds…
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4" data-testid="seed-cards">
      {seeds.map((s) => {
        const Icon = ICONS[s.category] ?? Sparkles;
        return (
          <button
            key={s.id}
            type="button"
            data-testid={`seed-card-${s.id}`}
            onClick={() => onSelect?.(s)}
            className="group text-left p-5 border border-zinc-900 bg-[#0A0A0C] hover:border-[#F5A524]/60 hover:bg-zinc-950 transition-all duration-300 rounded-sm"
          >
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2 text-[10px] uppercase tracking-[0.2em] text-zinc-500">
                <Icon size={12} strokeWidth={1.5} className="text-[#F5A524]" />
                {s.category}
              </div>
              <span className="text-[10px] font-mono-tech text-zinc-600 group-hover:text-zinc-400">
                seed.{s.id}
              </span>
            </div>
            <div className="font-heading text-lg text-zinc-100 mb-2">{s.label}</div>
            <p className="text-xs text-zinc-500 leading-relaxed line-clamp-3">
              {s.text}
            </p>
            <div className="mt-4 text-[11px] uppercase tracking-[0.18em] text-zinc-600 group-hover:text-[#F5A524] transition-colors">
              Use this seed →
            </div>
          </button>
        );
      })}
    </div>
  );
}
