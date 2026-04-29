import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import JsonView from "./JsonView";
import { ChevronDown, ChevronRight, RefreshCw } from "lucide-react";

const AGENT_COLORS = {
  pipeline: "text-[#F5A524]",
  narrative_parser: "text-blue-300",
  script_builder: "text-emerald-300",
  visual_planner: "text-purple-300",
  image_gen: "text-pink-300",
  tts: "text-amber-300",
  video: "text-cyan-300",
  transcriber: "text-zinc-300",
};

const STAGE_DOT = {
  start: "bg-blue-400",
  success: "bg-emerald-400",
  error: "bg-red-400",
  retry: "bg-amber-400",
};

export default function TracePanel({ storyId, autoRefresh = true }) {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState({});

  const fetchTrace = async () => {
    if (!storyId) return;
    setLoading(true);
    try {
      const { data } = await apiClient.get(`/stories/${storyId}/trace`);
      setEvents(data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTrace();
    if (!autoRefresh) return;
    const id = setInterval(fetchTrace, 2500);
    return () => clearInterval(id);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storyId, autoRefresh]);

  const fmtTime = (ts) => {
    const d = new Date(ts);
    return d.toISOString().substring(11, 23);
  };

  return (
    <div className="bg-black border border-zinc-900 rounded-md overflow-hidden" data-testid="trace-panel">
      <div className="flex items-center justify-between px-4 py-2 border-b border-zinc-900 bg-[#0A0A0C]">
        <div className="flex items-center gap-3">
          <div className="flex gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-red-500/70" />
            <span className="w-2.5 h-2.5 rounded-full bg-yellow-500/70" />
            <span className="w-2.5 h-2.5 rounded-full bg-green-500/70" />
          </div>
          <span className="font-mono-tech text-xs text-zinc-500 tracking-wide">
            /trace · {events.length} events
          </span>
        </div>
        <button
          type="button"
          onClick={fetchTrace}
          data-testid="trace-refresh"
          className="text-zinc-500 hover:text-[#F5A524] transition-colors"
        >
          <RefreshCw size={13} className={loading ? "animate-spin" : ""} />
        </button>
      </div>

      <div className="max-h-[480px] overflow-y-auto p-3 font-mono-tech text-xs leading-relaxed">
        {events.length === 0 && (
          <div className="text-zinc-600 px-2 py-4">// awaiting events…</div>
        )}
        {events.map((e) => {
          const id = e.id;
          const isOpen = !!open[id];
          const hasPayload = e.payload && Object.keys(e.payload).length > 0;
          return (
            <div key={id} className="px-2 py-1 hover:bg-zinc-950/60 rounded-sm">
              <button
                type="button"
                className="w-full flex items-start gap-2 text-left"
                onClick={() => hasPayload && setOpen((o) => ({ ...o, [id]: !o[id] }))}
                data-testid={`trace-event-${e.agent}-${e.stage}`}
              >
                <span className="text-zinc-600 shrink-0">{fmtTime(e.timestamp)}</span>
                <span className={`shrink-0 w-1.5 h-1.5 rounded-full mt-1.5 ${STAGE_DOT[e.stage] || "bg-zinc-500"}`} />
                <span className={`shrink-0 ${AGENT_COLORS[e.agent] || "text-zinc-300"}`}>
                  [{e.agent}]
                </span>
                <span className="shrink-0 text-zinc-500">{e.stage}</span>
                {e.latency_ms != null && (
                  <span className="shrink-0 text-amber-400">{e.latency_ms}ms</span>
                )}
                {e.model && <span className="shrink-0 text-zinc-600">({e.model})</span>}
                <span className="text-zinc-300 truncate">{e.message}</span>
                {hasPayload && (
                  <span className="ml-auto text-zinc-600 shrink-0">
                    {isOpen ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
                  </span>
                )}
              </button>
              {isOpen && hasPayload && (
                <div className="ml-12 mt-1 mb-2">
                  <JsonView data={e.payload} />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
