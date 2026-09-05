export default function EmptyState() {
  return (
    <div className="h-full flex flex-col items-center justify-center text-center px-8">
      <div className="w-11 h-11 rounded-full border border-line flex items-center justify-center mb-4">
        <div className="w-2 h-2 rounded-full bg-ink-faint" />
      </div>
      <p className="text-[13.5px] text-ink-dim max-w-[280px] leading-relaxed">
        No complaint analyzed yet. Fill in the intake form and submit to generate a
        live withdrawal prediction.
      </p>
    </div>
  );
}
