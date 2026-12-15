export default function TypingBox() {
  return (
    <div className="flex gap-1 self-start rounded-lg bg-gray-100 px-4 py-4">
      <span className="sr-only">L'assistant est en train d'écrire…</span>
      {["0ms", "150ms", "300ms"].map((animationDelay) => (
        <span
          key={animationDelay}
          style={{ animationDelay }}
          className="size-2 animate-bounce rounded-full bg-gray-400 motion-reduce:animate-none"
        />
      ))}
    </div>
  );
}
