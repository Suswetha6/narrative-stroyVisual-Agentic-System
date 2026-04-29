import { useState } from "react";
import { mediaUrl } from "@/lib/api";
import { ImageOff, Camera, Palette } from "lucide-react";

export default function StoryboardGallery({ scenes = [], plans = [] }) {
  const [active, setActive] = useState(null);
  if (!scenes.length) {
    return (
      <div
        data-testid="storyboard-empty"
        className="text-center text-zinc-500 text-sm py-16 border border-dashed border-zinc-900 rounded-md"
      >
        Storyboard frames will appear here as the image agent renders them.
      </div>
    );
  }
  const getPlan = (id) => plans.find((p) => p.scene_id === id);

  return (
    <>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6" data-testid="storyboard-gallery">
        {scenes.map((s) => {
          const p = getPlan(s.scene_id);
          return (
            <button
              key={s.scene_id}
              type="button"
              onClick={() => setActive({ scene: s, plan: p })}
              data-testid={`scene-card-${s.scene_id}`}
              className="group relative aspect-video overflow-hidden bg-zinc-950 border border-zinc-900 rounded-sm hover:border-[#F5A524]/60 transition-colors"
            >
              {s.image_path ? (
                <img
                  src={mediaUrl(s.image_path)}
                  alt={`Scene ${s.scene_id}`}
                  className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-zinc-700">
                  <ImageOff size={28} strokeWidth={1.4} />
                </div>
              )}
              <div className="absolute inset-0 bg-gradient-to-t from-black via-black/70 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300 flex flex-col justify-end p-4">
                <div className="text-[10px] uppercase tracking-[0.2em] text-[#F5A524] mb-1">
                  Scene {s.scene_id}
                </div>
                {p?.image_prompt && (
                  <div className="text-xs text-zinc-300 line-clamp-3">{p.image_prompt}</div>
                )}
              </div>
              <div className="absolute top-2 left-2 bg-black/70 px-2 py-0.5 rounded-sm text-[10px] font-mono-tech text-zinc-200">
                #{String(s.scene_id).padStart(2, "0")}
              </div>
            </button>
          );
        })}
      </div>

      {active && (
        <div
          data-testid="scene-detail-overlay"
          className="fixed inset-0 z-40 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4"
          onClick={() => setActive(null)}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="max-w-4xl w-full bg-[#0A0A0C] border border-zinc-800 rounded-sm overflow-hidden"
          >
            {active.scene.image_path && (
              <img src={mediaUrl(active.scene.image_path)} alt="" className="w-full" />
            )}
            <div className="p-6 space-y-3">
              <div className="text-[11px] uppercase tracking-[0.2em] text-[#F5A524]">
                Scene {active.scene.scene_id} · {active.scene.duration_seconds}s
              </div>
              {active.plan && (
                <>
                  <div className="flex flex-wrap gap-3 text-[11px] font-mono-tech text-zinc-400">
                    <span className="flex items-center gap-1.5"><Camera size={12} /> {active.plan.camera_angle}</span>
                    <span className="flex items-center gap-1.5"><Palette size={12} /> {active.plan.color_palette}</span>
                    <span>style: {active.plan.visual_style}</span>
                    <span>transition: {active.plan.transition_type}</span>
                  </div>
                  <div className="text-sm text-zinc-200 leading-relaxed">{active.plan.image_prompt}</div>
                  <div className="border-t border-zinc-900 pt-3 text-sm text-zinc-400 italic">
                    “{active.plan.narration}”
                  </div>
                </>
              )}
              {active.scene.audio_path && (
                <audio
                  controls
                  src={mediaUrl(active.scene.audio_path)}
                  className="w-full"
                  data-testid={`scene-audio-${active.scene.scene_id}`}
                />
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
