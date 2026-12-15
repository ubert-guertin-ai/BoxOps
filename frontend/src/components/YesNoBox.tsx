interface YesNoBoxProps {
  disabled: boolean;
  onAnswer: (answer: string) => void;
}

export default function YesNoBox({ disabled, onAnswer }: YesNoBoxProps) {
  return (
    <div className="flex gap-2">
      {["Oui", "Non"].map((answer) => (
        <button
          key={answer}
          type="button"
          disabled={disabled}
          onClick={() => onAnswer(answer)}
          className="min-w-24 rounded-lg border border-blue-600 px-4 py-2 text-sm text-blue-600 transition-colors duration-300 hover:bg-blue-50 disabled:pointer-events-none disabled:opacity-50"
        >
          {answer}
        </button>
      ))}
    </div>
  );
}
