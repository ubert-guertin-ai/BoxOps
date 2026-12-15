import type { FormEvent } from "react";

import type { FormField } from "~/services/chatService";

interface FormBoxProps {
  fields: FormField[];
  disabled: boolean;
  onSubmit: (answer: string) => void;
}

const inputStyle = "w-full rounded-lg border border-gray-300 bg-white px-3 py-1.5";

export default function FormBox({ fields, disabled, onSubmit }: FormBoxProps) {
  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);

    // One "Label: value" line per answered field
    const answer = fields
      .map((field) => ({ field, value: String(data.get(field.name)).trim() }))
      .filter(({ value }) => value)
      .map(({ field, value }) => [`${field.label}: ${value}`, field.unit].filter(Boolean).join(" "))
      .join("\n");

    if (answer) onSubmit(answer);
  }

  return (
    <form onSubmit={handleSubmit} className="rounded-lg border border-gray-200 p-4 text-sm">
      <fieldset disabled={disabled} className="flex flex-col gap-3 disabled:opacity-50">
        {fields.map((field) => (
          <label key={field.name} className="flex flex-col gap-1">
            <span className="font-medium">
              {field.label}
              {field.unit && ` (${field.unit})`}
              {field.required && " *"}
            </span>

            {field.type === "select" ? (
              <select name={field.name} required={field.required} className={inputStyle}>
                <option value="">Sélectionner…</option>
                {field.options?.map((option) => (
                  <option key={option}>{option}</option>
                ))}
              </select>
            ) : (
              <input
                type={field.type}
                name={field.name}
                required={field.required}
                min={field.type === "number" ? 0 : undefined}
                step="any"
                maxLength={200}
                className={inputStyle}
              />
            )}
          </label>
        ))}

        <button
          type="submit"
          className="self-start rounded-lg bg-blue-600 px-4 py-1.5 text-white enabled:hover:bg-blue-700"
        >
          Soumettre les détails
        </button>
      </fieldset>
    </form>
  );
}
