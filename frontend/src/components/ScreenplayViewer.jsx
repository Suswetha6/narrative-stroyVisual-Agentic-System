export default function ScreenplayViewer({ screenplay }) {
  if (!screenplay) {
    return (
      <div className="text-center text-zinc-500 text-sm py-16 border border-dashed border-zinc-900 rounded-md" data-testid="screenplay-empty">
        Screenplay will appear here once the Script Builder agent finishes.
      </div>
    );
  }
  return (
    <div className="flex justify-center" data-testid="screenplay-viewer">
      <div className="max-w-3xl w-full bg-[#FDFDF7] text-black p-12 shadow-2xl rounded-sm font-screenplay">
        <div className="text-center mb-12">
          <div className="text-2xl font-bold uppercase tracking-wider">{screenplay.title}</div>
          <div className="mt-3 text-sm italic">{screenplay.logline}</div>
        </div>
        {screenplay.blocks.map((b) => (
          <div key={b.scene_id} className="mb-8" data-testid={`screenplay-block-${b.scene_id}`}>
            <div className="font-bold uppercase mb-2">
              {String(b.scene_id).padStart(2, "0")}. {b.slug_line}
            </div>
            <div className="text-sm leading-relaxed whitespace-pre-line mb-3">{b.action}</div>
            {b.dialogue?.map((d, i) => (
              <div key={i} className="my-3 px-12">
                <div className="text-center font-bold uppercase">{d.character}</div>
                <div className="text-sm mt-1 text-center">{d.line}</div>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
