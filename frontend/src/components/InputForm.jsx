import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Send, Sparkles, Wand2, Loader2 } from "lucide-react";
import { apiClient } from "@/lib/api";
import { toast } from "sonner";
import VoiceRecorder from "./VoiceRecorder";

const VOICES = [
  { id: "fable", desc: "narrator" },
  { id: "onyx", desc: "deep" },
  { id: "nova", desc: "warm" },
  { id: "shimmer", desc: "bright" },
  { id: "alloy", desc: "neutral" },
  { id: "sage", desc: "wise" },
];

export default function InputForm({ initialText = "", initialSeedId = null, initialTitleHint = "" }) {
  const navigate = useNavigate();
  const [text, setText] = useState(initialText);
  const [voice, setVoice] = useState("fable");
  const [maxScenes, setMaxScenes] = useState(4);
  const [submitting, setSubmitting] = useState(false);
  const [titleHint, setTitleHint] = useState(initialTitleHint);
  const [seedId, setSeedId] = useState(initialSeedId);

  useEffect(() => {
    setText(initialText);
    setSeedId(initialSeedId);
    setTitleHint(initialTitleHint);
  }, [initialText, initialSeedId, initialTitleHint]);

  const submit = async (e) => {
    e?.preventDefault?.();
    if (text.trim().length < 10) {
      toast.error("Please enter at least 10 characters");
      return;
    }
    setSubmitting(true);
    try {
      const { data } = await apiClient.post("/stories", {
        input_text: text.trim(),
        title_hint: titleHint || null,
        seed_id: seedId,
        voice,
        max_scenes: maxScenes,
      });
      toast.success("Pipeline launched");
      navigate(`/story/${data.id}`);
    } catch (err) {
      toast.error(err?.response?.data?.detail || "Failed to start story");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={submit} className="glass rounded-2xl p-6 lg:p-8" data-testid="input-form">
      <div className="flex items-center gap-2 text-xs uppercase tracking-[0.22em] text-zinc-500 mb-4">
        <Wand2 size={14} strokeWidth={1.5} className="text-[#F5A524]" />
        Narrative input
      </div>

      <input
        type="text"
        data-testid="title-hint-input"
        placeholder="Working title (optional)"
        value={titleHint}
        onChange={(e) => setTitleHint(e.target.value)}
        className="cine-input w-full px-3 py-2 mb-4 text-sm rounded-sm"
      />

      <textarea
        data-testid="story-input"
        value={text}
        onChange={(e) => { setText(e.target.value); setSeedId(null); }}
        placeholder="A lighthouse keeper sees a stranded sailor in a violent storm…"
        rows={7}
        className="cine-input w-full px-4 py-3 resize-none rounded-sm font-screenplay text-base leading-relaxed"
      />

      <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
        <VoiceRecorder onTranscript={(t) => { setText(t); setSeedId(null); }} />
        <div className="flex items-center gap-4">
          <label className="text-[10px] uppercase tracking-[0.2em] text-zinc-500 flex items-center gap-2">
            Scenes
            <select
              data-testid="max-scenes-select"
              value={maxScenes}
              onChange={(e) => setMaxScenes(Number(e.target.value))}
              className="cine-input rounded-sm px-2 py-1 text-xs font-mono-tech"
            >
              {[3, 4, 5, 6].map((n) => (
                <option key={n} value={n} className="bg-zinc-950">{n}</option>
              ))}
            </select>
          </label>
          <label className="text-[10px] uppercase tracking-[0.2em] text-zinc-500 flex items-center gap-2">
            Voice
            <select
              data-testid="voice-select"
              value={voice}
              onChange={(e) => setVoice(e.target.value)}
              className="cine-input rounded-sm px-2 py-1 text-xs font-mono-tech"
            >
              {VOICES.map((v) => (
                <option key={v.id} value={v.id} className="bg-zinc-950">{v.id} — {v.desc}</option>
              ))}
            </select>
          </label>
        </div>
      </div>

      <div className="mt-6 flex items-center justify-between">
        <div className="text-[11px] text-zinc-500 font-mono-tech">
          {text.length}/5000 chars
        </div>
        <button
          type="submit"
          disabled={submitting}
          data-testid="generate-story-button"
          className="group inline-flex items-center gap-2 px-6 py-3 bg-[#F5A524] hover:bg-[#D97706] disabled:opacity-50 disabled:cursor-not-allowed text-black text-sm font-medium uppercase tracking-[0.16em] rounded-sm transition-colors shadow-lg shadow-amber-900/40"
        >
          {submitting ? (
            <>
              <Loader2 size={16} className="animate-spin" />
              Booting agents…
            </>
          ) : (
            <>
              <Sparkles size={16} strokeWidth={1.8} />
              Generate Story
              <Send size={14} strokeWidth={1.8} className="transition-transform group-hover:translate-x-0.5" />
            </>
          )}
        </button>
      </div>
    </form>
  );
}
