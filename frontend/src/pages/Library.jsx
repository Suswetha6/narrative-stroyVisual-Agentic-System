import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiClient, mediaUrl } from "@/lib/api";
import { Film, Loader2 } from "lucide-react";

const STATUS_COLOR = {
  done: "text-emerald-400",
  running: "text-[#F5A524]",
  pending: "text-zinc-500",
  error: "text-red-400",
};

export default function Library() {
  const [stories, setStories] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiClient
      .get("/stories")
      .then(({ data }) => setStories(data))
      .catch(() => setStories([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-6 lg:px-12 py-16" data-testid="library-page">
      <div className="text-[11px] uppercase tracking-[0.22em] text-[#F5A524] mb-4 flex items-center gap-3">
        <span className="w-12 h-px bg-[#F5A524]" /> archive
      </div>
      <h1 className="font-heading text-3xl sm:text-4xl lg:text-5xl font-light tracking-tight text-white mb-12">
        Story library
      </h1>

      {loading && (
        <div className="text-zinc-500 flex items-center gap-2 text-sm">
          <Loader2 className="animate-spin" size={16} /> loading…
        </div>
      )}

      {!loading && stories.length === 0 && (
        <div className="text-center py-24 border border-dashed border-zinc-900 rounded-md">
          <Film size={32} className="mx-auto text-zinc-700 mb-4" strokeWidth={1.2} />
          <div className="text-zinc-500 mb-4">No stories yet.</div>
          <Link
            to="/"
            data-testid="library-go-studio"
            className="text-[#F5A524] hover:underline text-sm uppercase tracking-[0.2em]"
          >
            Go to studio →
          </Link>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {stories.map((s) => (
          <Link
            key={s.id}
            to={`/story/${s.id}`}
            data-testid={`library-story-${s.id}`}
            className="group block border border-zinc-900 hover:border-[#F5A524]/60 rounded-sm overflow-hidden bg-zinc-950 transition-colors"
          >
            <div className="aspect-video relative overflow-hidden bg-black">
              {s.thumbnail ? (
                <img
                  src={mediaUrl(s.thumbnail)}
                  alt=""
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center">
                  <Film size={28} strokeWidth={1.2} className="text-zinc-800" />
                </div>
              )}
              <div className="absolute inset-0 bg-gradient-to-t from-black via-transparent to-transparent" />
            </div>
            <div className="p-4">
              <div className={`text-[10px] uppercase tracking-[0.22em] mb-2 ${STATUS_COLOR[s.status] || "text-zinc-500"}`}>
                ● {s.status}
              </div>
              <div className="font-heading text-base text-zinc-100 truncate">{s.title}</div>
              <div className="text-[11px] text-zinc-500 mt-1 font-mono-tech truncate">
                {new Date(s.created_at).toLocaleString()}
              </div>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
