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
    <div className="row">
      <label className="muted">
        Screenshot (optional)
        <input
          type="file"
          accept="image/*"
          disabled={disabled}
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
          style={{ display: "block", marginTop: 6 }}
        />
      </label>
      {file ? (
        <button type="button" onClick={() => onChange(null)} disabled={disabled}>
          Clear {file.name}
        </button>
      ) : null}
    </div>
  );
}
