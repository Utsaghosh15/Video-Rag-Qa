"use client";

import type { StatusResponse } from "@/lib/types";

export function ProcessingStatus({
  status,
  error,
}: {
  status: StatusResponse | null;
  error: string | null;
}) {
  return (
    <section className="panel stack">
      <h2>Processing status</h2>
      {error ? <p style={{ color: "var(--danger)" }}>{error}</p> : null}
      {!status && !error ? <p className="muted">Waiting for status…</p> : null}
      {status ? (
        <>
          <p>
            Status: <strong>{status.status}</strong> · Stage: <strong>
              {status.stage === "describe_frames"
                ? "Describing video frames"
                : status.stage.replaceAll("_", " ")}
            </strong>
          </p>
          <p className="muted">Progress: {Math.round(status.progress * 100)}%</p>
          {status.error ? <p style={{ color: "var(--danger)" }}>{status.error}</p> : null}
        </>
      ) : null}
    </section>
  );
}
