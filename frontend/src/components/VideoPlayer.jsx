import { mediaUrl } from "@/lib/api";
import { Download, Film } from "lucide-react";

export default function VideoPlayer({ videoPath, status }) {
  if (!videoPath) {
    return (
      <div
        data-testid="video-empty"
        className="aspect-video w-full max-w-5xl mx-auto bg-black border border-zinc-900 rounded-md flex flex-col items-center justify-center gap-3 text-zinc-500"
      >
        <Film size={32} strokeWidth={1.2} />
        <div className="text-sm">
          {status === "error"
            ? "Video assembly failed — check trace."
            : "Final video will render here once assembly is complete."}
        </div>
      </div>
    );
  }
  const url = mediaUrl(videoPath);
  return (
    <div className="max-w-5xl mx-auto" data-testid="video-player">
      <div className="aspect-video bg-black border border-white/10 rounded-md overflow-hidden shadow-2xl">
        <video
          controls
          className="w-full h-full object-contain"
          src={url}
        />
      </div>
      <div className="mt-3 flex justify-end">
        <a
          href={url}
          download
          data-testid="video-download"
          className="inline-flex items-center gap-2 px-4 py-2 text-xs uppercase tracking-[0.18em] border border-zinc-800 text-zinc-300 hover:border-[#F5A524] hover:text-[#F5A524] transition-colors rounded-sm"
        >
          <Download size={14} strokeWidth={1.5} /> Download MP4
        </a>
      </div>
    </div>
  );
}
