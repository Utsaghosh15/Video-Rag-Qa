"use client";

export function ScreenshotAttach({
  file,
  onChange,
  disabled = false,
}: {
  file: File | null;
  onChange: (file: File | null) => void;
  disabled?: boolean;
}) {
  return (
    <div className="stack">
      <label className={disabled ? "attach-button is-disabled" : "attach-button"}>
        <span>{file ? file.name : "Attach a screenshot"}</span>
        <input
          className="visually-hidden"
          type="file"
          accept="image/*"
          disabled={disabled}
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        />
      </label>
      {file ? (
        <button type="button" onClick={() => onChange(null)} disabled={disabled}>
          Clear screenshot
        </button>
      ) : null}
    </div>
  );
}
