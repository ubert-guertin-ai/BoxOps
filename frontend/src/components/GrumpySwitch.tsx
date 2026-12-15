interface GrumpySwitchProps {
  checked: boolean;
  disabled: boolean;
  onChange: (checked: boolean) => void;
}

// Switches the bot between the friendly assistant and the grumpy seller
export default function GrumpySwitch({ checked, disabled, onChange }: GrumpySwitchProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      disabled={disabled}
      onClick={() => onChange(!checked)}
      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition-colors disabled:opacity-50 ${
        checked
          ? "border-red-600 bg-red-50 text-red-700"
          : "border-gray-300 text-gray-600 hover:bg-gray-50"
      }`}
    >
      <span aria-hidden="true">{checked ? "🤬" : "🙂"}</span>
      Mode bourru
      <span
        aria-hidden="true"
        className={`flex h-5 w-9 rounded-full p-0.5 transition-colors ${
          checked ? "bg-red-600" : "bg-gray-300"
        }`}
      >
        <span
          className={`size-4 rounded-full bg-white transition-transform ${
            checked ? "translate-x-4" : ""
          }`}
        />
      </span>
    </button>
  );
}
