import {
  BrainCircuit,
  ScrollText,
  Eye,
  ImageIcon,
  AudioLines,
  Clapperboard,
  Check,
  X,
  Loader2,
  Circle,
} from "lucide-react";

const STAGE_META = {
  narrative_parser: { label: "Narrative Parser", subtitle: "Gemini 3 Flash", Icon: BrainCircuit },
  script_builder: { label: "Script Builder", subtitle: "Gemini 3 Flash", Icon: ScrollText },
  visual_planner: { label: "Visual Planner", subtitle: "Gemini 3 Flash", Icon: Eye },
  image_gen: { label: "Image Gen", subtitle: "Nano Banana", Icon: ImageIcon },
  tts: { label: "Narration", subtitle: "OpenAI TTS-1", Icon: AudioLines },
  video: { label: "Video Assembly", subtitle: "FFmpeg", Icon: Clapperboard },
};

const statusBg = (status) => {
  switch (status) {
    case "running":
      return "border-[#F5A524] bg-amber-500/10 pulse-glow";
    case "done":
      return "border-emerald-700/60 bg-emerald-500/5";
    case "error":
      return "border-red-700/60 bg-red-500/5";
    default:
      return "border-zinc-800 bg-zinc-950";
  }
};

const StatusIcon = ({ status }) => {
  if (status === "running") return <Loader2 size={14} className="animate-spin text-[#F5A524]" />;
  if (status === "done") return <Check size={14} className="text-emerald-400" strokeWidth={2.4} />;
  if (status === "error") return <X size={14} className="text-red-400" strokeWidth={2.4} />;
  return <Circle size={14} className="text-zinc-600" strokeWidth={1.5} />;
};

export default function PipelineVisualizer({ stages = [] }) {
  return (
    <div className="w-full" data-testid="pipeline-visualizer">
      <div className="flex items-stretch gap-0 overflow-x-auto pb-4">
        {stages.map((stage, i) => {
          const meta = STAGE_META[stage.name] || {
            label: stage.name,
            subtitle: "agent",
            Icon: BrainCircuit,
          };
          const Icon = meta.Icon;
          const isLast = i === stages.length - 1;
          const next = stages[i + 1];
          const beamActive =
            stage.status === "done" && next && (next.status === "running" || next.status === "done");
          const beamRunning =
            stage.status === "running" || beamActive;

          return (
            <div key={stage.name} className="flex items-stretch min-w-fit">
              <div
                data-testid={`pipeline-node-${stage.name}`}
                className={`relative flex flex-col gap-2 p-4 min-w-[170px] border rounded-md transition-all duration-300 ${statusBg(
                  stage.status
                )}`}
              >
                <div className="flex items-center justify-between">
                  <Icon size={18} strokeWidth={1.5} className="text-zinc-300" />
                  <StatusIcon status={stage.status} />
                </div>
                <div className="font-heading text-sm text-zinc-50 leading-tight">
                  {meta.label}
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-zinc-500 font-mono-tech">
                  {meta.subtitle}
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] mt-1">
                  <span
                    className={
                      stage.status === "done"
                        ? "text-emerald-400"
                        : stage.status === "running"
                        ? "text-[#F5A524]"
                        : stage.status === "error"
                        ? "text-red-400"
                        : "text-zinc-600"
                    }
                  >
                    ● {stage.status}
                  </span>
                </div>
              </div>
              {!isLast && (
                <div className="flex items-center px-1 min-w-[40px]">
                  <div className="h-px w-full bg-zinc-800 relative overflow-hidden">
                    {beamRunning && (
                      <div className="absolute inset-0 beam-flow" />
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
