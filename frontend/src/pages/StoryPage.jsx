import { useEffect, useMemo, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { apiClient } from "@/lib/api";
import PipelineVisualizer from "@/components/PipelineVisualizer";
import StoryboardGallery from "@/components/StoryboardGallery";
import ScreenplayViewer from "@/components/ScreenplayViewer";
import VideoPlayer from "@/components/VideoPlayer";
import TracePanel from "@/components/TracePanel";
import JsonView from "@/components/JsonView";
import { ArrowLeft, Hash, Loader2 } from "lucide-react";

const TABS = [
  { id: "video", label: "Video" },
  { id: "storyboard", label: "Storyboard" },
  { id: "screenplay", label: "Screenplay" },
  { id: "narrative", label: "JSON Narrative" },
  { id: "trace", label: "Trace" },
];

export default function StoryPage() {
  const { id } = useParams();
  const [story, setStory] = useState(null);
  const [error, setError] = useState(null);
  const [tab, setTab] = useState("storyboard");

  useEffect(() => {
    let cancelled = false;
    const fetchStory = async () => {
      try {
        const { data } = await apiClient.get(`/stories/${id}`);
        if (!cancelled) setStory(data);
      } catch (e) {
        if (!cancelled) setError(e?.response?.data?.detail || "Story not found");
      }
    };
    fetchStory();
    const interval = setInterval(() => {
      if (!cancelled && story?.status !== "done" && story?.status !== "error") {
        fetchStory();
      }
    }, 2500);
    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, story?.status]);

  const overallStatus = story?.status || "pending";

  // Auto-switch to video tab when video is ready
  useEffect(() => {
    if (story?.video_path && tab === "storyboard") setTab("video");
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [story?.video_path]);

  const counts = useMemo(() => ({
    scenes: story?.scene_assets?.length || 0,
    chars: story?.parsed_narrative?.characters?.length || 0,
  }), [story]);

  if (error) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-32 text-center">
        <h2 className="font-heading text-2xl text-zinc-100 mb-4">Story not found</h2>
        <p className="text-zinc-500 mb-8">{error}</p>
        <Link to="/" className="text-[#F5A524] underline">Back to studio</Link>
      </div>
    );
  }

  if (!story) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-32 text-center">
        <Loader2 className="animate-spin mx-auto text-[#F5A524] mb-4" />
        <p className="text-zinc-500">Loading story…</p>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-6 lg:px-12 py-12" data-testid="story-page">
      <Link
        to="/"
        data-testid="back-to-studio"
        className="inline-flex items-center gap-2 text-xs uppercase tracking-[0.2em] text-zinc-500 hover:text-[#F5A524] transition-colors mb-6"
      >
        <ArrowLeft size={14} /> back to studio
      </Link>

      <div className="flex flex-wrap items-end justify-between gap-6 mb-8">
        <div>
          <div className="flex items-center gap-3 text-[11px] uppercase tracking-[0.22em] text-zinc-500 mb-2 font-mono-tech">
            <Hash size={12} /> {story.id.substring(0, 8)} ·
            <span
              className={
                overallStatus === "done"
                  ? "text-emerald-400"
                  : overallStatus === "error"
                  ? "text-red-400"
                  : "text-[#F5A524]"
              }
              data-testid="story-status"
            >
              {overallStatus}
            </span>
          </div>
          <h1 className="font-heading text-3xl sm:text-4xl lg:text-5xl font-light tracking-tight text-white">
            {story.title}
          </h1>
          {story.parsed_narrative && (
            <div className="mt-2 text-sm text-zinc-400">
              {story.parsed_narrative.genre} · {story.parsed_narrative.tone} · {counts.scenes} scenes · {counts.chars} characters
            </div>
          )}
        </div>
      </div>

      {/* Pipeline */}
      <section className="mb-10">
        <div className="text-[11px] uppercase tracking-[0.22em] text-zinc-500 mb-3">
          Multi-agent pipeline
        </div>
        <PipelineVisualizer stages={story.stages} />
      </section>

      {/* Tabs */}
      <div className="border-b border-zinc-900 mb-8" data-testid="story-tabs">
        <div className="flex flex-wrap gap-1">
          {TABS.map((t) => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              data-testid={`tab-${t.id}`}
              className={`px-5 py-3 text-xs uppercase tracking-[0.2em] border-b-2 transition-colors ${
                tab === t.id
                  ? "border-[#F5A524] text-[#F5A524]"
                  : "border-transparent text-zinc-500 hover:text-zinc-200"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      <div>
        {tab === "video" && <VideoPlayer videoPath={story.video_path} status={overallStatus} />}
        {tab === "storyboard" && (
          <StoryboardGallery scenes={story.scene_assets || []} plans={story.visual_plans || []} />
        )}
        {tab === "screenplay" && <ScreenplayViewer screenplay={story.screenplay} />}
        {tab === "narrative" && (
          <div className="bg-black border border-zinc-900 rounded-md p-6" data-testid="narrative-json">
            {story.parsed_narrative ? (
              <JsonView data={story.parsed_narrative} defaultOpen />
            ) : (
              <div className="text-sm text-zinc-500">Narrative JSON will appear after parsing.</div>
            )}
          </div>
        )}
        {tab === "trace" && <TracePanel storyId={story.id} />}
      </div>
    </div>
  );
}
