import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import InputForm from "@/components/InputForm";
import SeedCards from "@/components/SeedCards";
import { ArrowDown, BrainCircuit, ScrollText, Eye, ImageIcon, AudioLines, Clapperboard } from "lucide-react";
import { apiClient, mediaUrl } from "@/lib/api";

const AGENT_LIST = [
  { Icon: BrainCircuit, label: "Narrative Parser" },
  { Icon: ScrollText, label: "Script Builder" },
  { Icon: Eye, label: "Visual Planner" },
  { Icon: ImageIcon, label: "Image Generator" },
  { Icon: AudioLines, label: "Narrator (TTS)" },
  { Icon: Clapperboard, label: "Video Assembler" },
];

export default function Home() {
  const [selectedSeed, setSelectedSeed] = useState(null);
  const [recent, setRecent] = useState([]);

  useEffect(() => {
    apiClient
      .get("/stories")
      .then(({ data }) => setRecent(data.slice(0, 4)))
      .catch(() => setRecent([]));
  }, []);

  return (
    <div className="relative">
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-zinc-900">
        <div
          className="absolute inset-0 opacity-30"
          style={{
            backgroundImage:
              "url('https://images.pexels.com/photos/6699772/pexels-photo-6699772.jpeg')",
            backgroundSize: "cover",
            backgroundPosition: "center",
          }}
        />
        <div className="absolute inset-0 bg-gradient-to-b from-black/70 via-black/85 to-[#050505]" />
        <div className="relative max-w-7xl mx-auto px-6 lg:px-12 py-24 lg:py-32">
          <div className="text-[11px] uppercase tracking-[0.3em] text-[#F5A524] mb-6 flex items-center gap-3">
            <span className="w-12 h-px bg-[#F5A524]" />
            multi-agent storytelling pipeline
          </div>
          <h1 className="font-heading text-4xl sm:text-5xl lg:text-7xl font-light tracking-tighter text-white leading-[1.05] max-w-5xl">
            Turn a sentence into a
            <span className="text-[#F5A524] italic"> film.</span>
            <br />
            Six agents, one storyboard.
          </h1>
          <p className="mt-8 text-base lg:text-lg text-zinc-400 max-w-2xl leading-relaxed">
            Type a story — or speak it. Six modular AI agents parse it, write the
            screenplay, plan each shot, render the storyboard, narrate it, and cut
            the final video. Every step is traceable, deterministic, reproducible.
          </p>
          <div className="mt-10 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
            {AGENT_LIST.map(({ Icon, label }, i) => (
              <div
                key={label}
                className="flex items-center gap-2 px-3 py-2 border border-zinc-900 bg-zinc-950/40 rounded-sm"
                data-testid={`hero-agent-${i}`}
              >
                <Icon size={14} strokeWidth={1.5} className="text-[#F5A524]" />
                <span className="text-[11px] uppercase tracking-[0.14em] text-zinc-300 truncate">
                  {label}
                </span>
              </div>
            ))}
          </div>
          <a
            href="#composer"
            className="mt-12 inline-flex items-center gap-2 text-xs uppercase tracking-[0.22em] text-zinc-400 hover:text-[#F5A524] transition-colors"
            data-testid="hero-scroll-cta"
          >
            <ArrowDown size={14} strokeWidth={1.5} /> Start composing
          </a>
        </div>
      </section>

      {/* Composer */}
      <section id="composer" className="max-w-7xl mx-auto px-6 lg:px-12 py-20">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10">
          <div className="lg:col-span-7">
            <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500 mb-3">
              01 / Compose
            </div>
            <h2 className="font-heading text-2xl sm:text-3xl lg:text-4xl font-medium tracking-tight text-white mb-8">
              Speak it. Type it. Or pick a seed.
            </h2>
            <InputForm
              initialText={selectedSeed?.text ?? ""}
              initialSeedId={selectedSeed?.id ?? null}
              initialTitleHint={selectedSeed?.label ?? ""}
            />
          </div>
          <div className="lg:col-span-5">
            <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500 mb-3">
              02 / Or use a seed
            </div>
            <h3 className="font-heading text-xl sm:text-2xl text-white mb-6">
              Three pre-tested narratives.
            </h3>
            <SeedCards onSelect={setSelectedSeed} />
          </div>
        </div>
      </section>

      {/* Recent stories */}
      {recent.length > 0 && (
        <section className="max-w-7xl mx-auto px-6 lg:px-12 pb-24">
          <div className="flex items-end justify-between mb-6">
            <div>
              <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500 mb-2">
                03 / Recent runs
              </div>
              <h3 className="font-heading text-xl sm:text-2xl text-white">From the studio</h3>
            </div>
            <Link
              to="/library"
              data-testid="home-view-library"
              className="text-xs uppercase tracking-[0.2em] text-zinc-400 hover:text-[#F5A524] transition-colors"
            >
              View library →
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {recent.map((s) => (
              <Link
                key={s.id}
                to={`/story/${s.id}`}
                data-testid={`recent-story-${s.id}`}
                className="group block aspect-video relative overflow-hidden border border-zinc-900 hover:border-[#F5A524]/50 rounded-sm transition-colors bg-zinc-950"
              >
                {s.thumbnail ? (
                  <img
                    src={mediaUrl(s.thumbnail)}
                    alt=""
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-700"
                  />
                ) : (
                  <div className="w-full h-full bg-gradient-to-br from-zinc-900 to-black" />
                )}
                <div className="absolute inset-0 bg-gradient-to-t from-black via-black/40 to-transparent" />
                <div className="absolute bottom-3 left-3 right-3">
                  <div className="text-[10px] uppercase tracking-[0.2em] text-[#F5A524] mb-1">
                    {s.status}
                  </div>
                  <div className="text-sm text-zinc-100 truncate font-heading">{s.title}</div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
