import { useMemo, useState } from "react";
import { ChevronRight, ChevronDown } from "lucide-react";

// Tokenize JSON text into colorized spans without recursing through React.
function colorize(jsonText) {
  const tokens = [];
  const regex =
    /"(?:\\.|[^"\\])*"\s*:|"(?:\\.|[^"\\])*"|\b(?:true|false|null)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g;

  let last = 0;
  let m;
  while ((m = regex.exec(jsonText)) !== null) {
    if (m.index > last) {
      tokens.push({ t: "punct", v: jsonText.slice(last, m.index) });
    }
    const raw = m[0];
    if (/^"/.test(raw) && /:$/.test(raw)) {
      tokens.push({ t: "key", v: raw });
    } else if (/^"/.test(raw)) {
      tokens.push({ t: "string", v: raw });
    } else if (/true|false/.test(raw)) {
      tokens.push({ t: "bool", v: raw });
    } else if (/null/.test(raw)) {
      tokens.push({ t: "null", v: raw });
    } else {
      tokens.push({ t: "num", v: raw });
    }
    last = m.index + raw.length;
  }
  if (last < jsonText.length) {
    tokens.push({ t: "punct", v: jsonText.slice(last) });
  }
  return tokens;
}

const CLS = {
  key: "text-[#F5A524]",
  string: "text-emerald-300",
  bool: "text-blue-300",
  null: "text-zinc-500",
  num: "text-amber-300",
  punct: "text-zinc-400",
};

export default function JsonView({ data, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen);
  const text = useMemo(() => {
    try {
      return JSON.stringify(data, null, 2);
    } catch {
      return String(data);
    }
  }, [data]);
  const tokens = useMemo(() => colorize(text || ""), [text]);

  const summary =
    Array.isArray(data)
      ? `[${data.length}]`
      : data && typeof data === "object"
      ? `{${Object.keys(data).length}}`
      : text;

  return (
    <div className="font-mono-tech text-xs" data-testid="json-view">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-1 text-zinc-400 hover:text-[#F5A524]"
      >
        {open ? <ChevronDown size={11} /> : <ChevronRight size={11} />}
        <span className="text-zinc-500">{summary}</span>
      </button>
      {open && (
        <pre className="mt-2 whitespace-pre-wrap leading-relaxed">
          {tokens.map((tok, i) => (
            <span key={i} className={CLS[tok.t] || CLS.punct}>
              {tok.v}
            </span>
          ))}
        </pre>
      )}
    </div>
  );
}
