import { useEffect, useRef, useState } from "react";
import { Mic, Square, Loader2 } from "lucide-react";
import { apiClient } from "@/lib/api";
import { toast } from "sonner";

export default function VoiceRecorder({ onTranscript }) {
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const mediaRef = useRef(null);
  const chunksRef = useRef([]);
  const tickRef = useRef(null);

  useEffect(() => () => {
    if (mediaRef.current && mediaRef.current.state !== "inactive") {
      mediaRef.current.stop();
    }
    if (tickRef.current) clearInterval(tickRef.current);
  }, []);

  const start = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream, { mimeType: "audio/webm" });
      chunksRef.current = [];
      mr.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: "audio/webm" });
        await sendForTranscription(blob);
      };
      mr.start();
      mediaRef.current = mr;
      setElapsed(0);
      tickRef.current = setInterval(() => setElapsed((s) => s + 1), 1000);
      setRecording(true);
    } catch (e) {
      toast.error("Microphone access denied");
    }
  };

  const stop = () => {
    if (mediaRef.current && mediaRef.current.state !== "inactive") {
      mediaRef.current.stop();
    }
    if (tickRef.current) clearInterval(tickRef.current);
    setRecording(false);
  };

  const sendForTranscription = async (blob) => {
    setTranscribing(true);
    try {
      const fd = new FormData();
      fd.append("file", blob, "audio.webm");
      const { data } = await apiClient.post("/transcribe", fd, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      onTranscript?.(data.text);
      toast.success(`Transcribed in ${data.latency_ms}ms`);
    } catch (e) {
      toast.error("Transcription failed");
    } finally {
      setTranscribing(false);
    }
  };

  const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

  return (
    <div className="flex items-center gap-3" data-testid="voice-recorder">
      {!recording && !transcribing && (
        <button
          type="button"
          data-testid="voice-record-start"
          onClick={start}
          className="flex items-center gap-2 px-4 py-2 text-xs uppercase tracking-[0.18em] border border-zinc-800 text-zinc-300 hover:border-[#F5A524] hover:text-[#F5A524] transition-colors"
        >
          <Mic size={14} strokeWidth={1.5} /> Record voice
        </button>
      )}
      {recording && (
        <button
          type="button"
          data-testid="voice-record-stop"
          onClick={stop}
          className="flex items-center gap-2 px-4 py-2 text-xs uppercase tracking-[0.18em] border border-red-700 text-red-400 hover:bg-red-950/40 transition-colors"
        >
          <Square size={12} strokeWidth={2} fill="currentColor" />
          <span className="font-mono-tech">{fmt(elapsed)}</span> stop
        </button>
      )}
      {transcribing && (
        <div className="flex items-center gap-2 text-xs text-zinc-400 font-mono-tech">
          <Loader2 size={14} className="animate-spin" /> transcribing…
        </div>
      )}
    </div>
  );
}
